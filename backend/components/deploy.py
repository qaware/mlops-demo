import mlflow
from kfp.v2.dsl import InputPath, component, Model, Artifact


@component(base_image='python:3.8', packages_to_install=["google-cloud-aiplatform", 'pymongo', 'bentoml'])
def deploy(data_path: str, bucket_name: str, trained_model: InputPath(Model),
           evaluation_ok: bool, endpoint_name: str,
           display_name: str, storage_type: str) -> str:


    def store_data_gcp():
        from google.cloud import storage
        import json
        import re

        client = storage.Client()
        bucket = client.bucket(bucket_name)

        with open('tmp.json', 'w', encoding='utf-8') as f:
            json.dump({'progress': 'deploy_done'}, f, ensure_ascii=False, indent=4)

        path = re.findall(r'gs://[a-zA-Z-]*/\s*([^\n\r]*)', data_path)
        target_blob = bucket.blob(f'{path.pop()}api/progress.json')

        with open('tmp.json', 'r') as f:
            target_blob.upload_from_file(f)

    def store_data_mongodb():
        from pymongo import MongoClient
        mongodb_uri = f'mongodb://root:example@mongodb:27017'
        client = MongoClient(mongodb_uri)
        db = client['mlops-demo']

        progress_collection = db['progress']
        progress_document = {'_id': 'step', 'status': 'deploy_done'}
        progress_collection.replace_one({'_id': 'step'}, progress_document, upsert=True)

        client.close()

    if storage_type == 'mongodb':
        store_data_mongodb()
    elif storage_type == 'gcp':
        store_data_gcp()

    return 'ok'
