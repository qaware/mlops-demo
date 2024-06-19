import json
import os

from flask import Flask, request, Response
from flask_cors import CORS
from google.cloud import storage
from pymongo import MongoClient

from pipeline import run_pipeline

app = Flask(__name__)

GCS_BUCKET_NAME = 'ai-gilde-kubeflowpipelines-default'
DATA_PATH = 'gs://{}/demo/'.format(GCS_BUCKET_NAME)

STORAGE_TYPE = 'mongodb'

cors = CORS(app, resources={r"/*": {"origins": "*"}})


def set_status_pipeline_started_mongo_db():
    mongodb_uri = f'mongodb://root:example@mongodb.kubeflow:27017'
    client = MongoClient(mongodb_uri)
    db = client['mlops-demo']
    plot_collection = db['progress']
    document = {
        '_id': 'step',
        'status': 'pipeline_started'
    }
    plot_collection.replace_one({'_id': 'step'}, document, upsert=True)


@app.route('/run/', methods=['POST'])
def run():
    content_type = request.headers.get('Content-Type')
    if content_type == 'application/json':
        print(request.data)
        run_pipeline(json.loads(request.data), os.environ['KUBEFLOW_URL'], os.environ['ENDPOINT_ID'])

        if STORAGE_TYPE == 'mongodb':
            set_status_pipeline_started_mongo_db()

        return "OK"
    else:
        return 'Content-Type not supported!'


# Needs Permission 'Storage Object User'
@app.route('/status/', methods=['GET'])
def status():
    if STORAGE_TYPE == 'mongodb':
        return get_status_mongo_db()
    elif STORAGE_TYPE == 'gcp':
        return get_status_gcp()


def get_status_mongo_db():
    mongodb_uri = f'mongodb://root:example@mongodb.kubeflow:27017'
    client = MongoClient(mongodb_uri)
    db = client['mlops-demo']
    plot_collection = db['progress']
    cursor = plot_collection.find({'_id': 'step'})
    for document in cursor:
        return document.get('status')


def get_status_gcp():
    storage_client = storage.Client()
    bucket = storage_client.bucket(GCS_BUCKET_NAME)
    blob = bucket.blob('demo/api/progress.json')
    return Response(blob.download_as_string(), mimetype='application/json')


# Needs Permission 'Storage Object User'
@app.route('/reset-status/', methods=['GET'])
def reset_status():
    storage_client = storage.Client()

    bucket = storage_client.bucket(GCS_BUCKET_NAME)

    with open('tmp.json', 'w', encoding='utf-8') as f:
        json.dump({'progress': 'reset'}, f, ensure_ascii=False, indent=4)

    target_blob = bucket.blob(f'demo/api/progress.json')

    with open('tmp.json', 'r') as f:
        target_blob.upload_from_file(f)

    return "OK"


# Needs Permission 'Vertex AI User'
@app.route('/predict/', methods=['POST'])
def predict():
    import requests
    content_type = request.headers.get('Content-Type')
    if content_type == 'application/json':
        data = json.loads(request.data)['instances']
        url = "http://mlops-demo-serving.default.svc.cluster.local:3080/predict"
        payload = {
            "data": data
        }

        predictions = requests.post(url, json=payload)

        return predictions.json()
    else:
        return 'Content-Type not supported!'


@app.route('/plot/', methods=['GET'])
def get_plot():
    if STORAGE_TYPE == 'mongodb':
        return get_plot_mongo_db()
    elif STORAGE_TYPE == 'gcp':
        return get_plot_gcp()


def get_plot_gcp():
    storage_client = storage.Client()
    bucket = storage_client.bucket(GCS_BUCKET_NAME)
    blob = bucket.blob(f'demo/plot/plot.html')
    blob.download_to_filename('plot.html')
    with open('plot.html', 'r') as file:
        return file.read()


def get_plot_mongo_db():
    mongodb_uri = f'mongodb://root:example@mongodb.kubeflow:27017'
    client = MongoClient(mongodb_uri)
    db = client['mlops-demo']
    plot_collection = db['plot']
    cursor = plot_collection.find({'_id': 'plot'})
    for document in cursor:
        return document.get('object')


@app.route('/health/')
def health():
    return "OK"


def extract_gc_object_name(uri):
    return "/".join(uri.split("/")[3:])


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
