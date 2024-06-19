import os
import pickle

import bentoml
import mlflow
from pymongo import MongoClient
from tensorflow.keras.preprocessing.sequence import pad_sequences

STORAGE_TYPE = "mongo"


@bentoml.service(http={"port": 3080})
class MlopsDemo:
    @bentoml.api
    def predict(self, data):
        mlflow.set_tracking_uri("http://mlflow-service.kubeflow.svc.cluster.local:5000")
        os.environ["AWS_ACCESS_KEY_ID"] = "test"
        os.environ["AWS_SECRET_ACCESS_KEY"] = "test"
        os.environ["AWS_DEFAULT_REGION"] = "eu-central-1"
        os.environ["MLFLOW_S3_ENDPOINT_URL"] = "http://s3-bucket.kubeflow:4566/"

        client = mlflow.MlflowClient()
        model_metadata = client.search_model_versions("name='mlops-demo'")
        latest_model_version = model_metadata[0].version

        model = mlflow.tensorflow.load_model(f"models:/mlops-demo/{latest_model_version}")

        # Retrieve the tokenizer
        mongodb_uri = f'mongodb://root:example@mongodb.kubeflow.svc.cluster.local:27017'
        client = MongoClient(mongodb_uri)
        db = client['mlops-demo']

        tokenizer_collection = db['tokenizer']
        tokenizer_document = tokenizer_collection.find_one({'_id': 'tokenizer'})

        tokenizer = pickle.loads(tokenizer_document['object'])
        max_len = tokenizer_document['max_len']

        prediction = []

        new_sequences = tokenizer.texts_to_sequences(data)

        new_padded_sequences = pad_sequences(new_sequences, padding='post', maxlen=max_len)
        predictions = model.predict(new_padded_sequences)

        # Convert predictions to a list (if they are not already)
        # Here we use tolist() to convert the NumPy array to a Python list
        predictions_list = predictions.tolist()

        for pred in predictions_list:
            if pred[0] > 0.5:
                prediction.append('positive')
            else:
                prediction.append('negative')

        return prediction
