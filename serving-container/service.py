import os
import pickle

import tensorflow as tf
from google.cloud import storage
from tensorflow.keras.preprocessing.sequence import pad_sequences
import bentoml

@bentoml.service(http={"port": 3080})
class MlopsDemo:
    def index(self, request):
        self.MLFLOW_RUN_ID = os.getenv("MLFLOW_RUN_ID", "your_default_run_id_here")
        self.MLFLOW_TRACKING_URI = "http://your_mlflow_server:5000"
        bentoml.mlflow.import_model(
            'my_mlflow_model',
            model_uri="runs:/<mlflow_run_id>/run-relative/path/to/model",
            signatures={
                "predict": {"batchable": True},
            }
        )

    @bentoml.api
    def predict(self, data):
        storage_uri = os.environ['AIP_STORAGE_URI']

        print('storage URI:', storage_uri)
        # print('model ID:', modelId)

        model = tf.keras.models.load_model(storage_uri)

        # Retrieve the tokenizer

        storage_client = storage.Client()

        tokenizer_uri = storage_uri + "/tokenizer/tokenizer.pickle"
        max_len_uri = storage_uri + "/tokenizer/max_len.pickle"

        bucket_name = tokenizer_uri.split("/")[2]

        # extract file name by splitting string to remove gs:// prefix and bucket name
        # rejoin to rebuild the file path
        object_name = "/".join(tokenizer_uri.split("/")[3:])
        object_name_max_len = "/".join(max_len_uri.split("/")[3:])

        bucket = storage_client.bucket(bucket_name)
        blob = bucket.blob(object_name)
        blob.download_to_filename('tokenizer.pickle')

        blob2 = bucket.blob(object_name_max_len)
        blob2.download_to_filename('max_len.pickle')

        with open('tokenizer.pickle', 'rb') as handle:
            tokenizer = pickle.load(handle)

        with open('max_len.pickle', 'rb') as handle:
            max_len = pickle.load(handle)

        # Prediction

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

def extract_gc_object_name(uri):
    return "/".join(uri.split("/")[3:])