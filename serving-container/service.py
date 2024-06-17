import os
import pickle

import tensorflow as tf
from google.cloud import storage
from tensorflow.keras.preprocessing.sequence import pad_sequences
import bentoml
import mlflow
from pymongo import MongoClient

STORAGE_TYPE = "mongo"

@bentoml.service(http={"port": 3080})
class MlopsDemo:
    @bentoml.api
    def predict(self, data):
        mlflow.set_tracking_uri("http://mlflow-service.kubeflow.svc.cluster.local:5000")

        # ToDo load model

        # Retrieve the tokenizer
        mongodb_uri = f'mongodb://root:example@mongodb:27017'
        client = MongoClient(mongodb_uri)
        db = client['mlops-demo']

        tokenizer_collection = db['tokenizer']
        tokenizer_document = tokenizer_collection.find_one({'_id': 'tokenizer'})

        tokenizer = pickle.loads(tokenizer_document['object'])

        prediction = []

        new_sequences = tokenizer.texts_to_sequences(data)

        new_padded_sequences = pad_sequences(new_sequences, padding='post', maxlen=20) # ToDo get max length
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