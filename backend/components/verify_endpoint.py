from kfp.v2.dsl import InputPath, component, Dataset


@component(base_image='python:3.11', packages_to_install=["requests", "pymongo"])
def verify_endpoint(data_path: str, bucket_name: str, endpoint: str, test_data_file: InputPath(Dataset)):
    import requests
    data = ['this is cool', 'this is bad']

    url = "http://mlops-demo-serving.default.svc.cluster.local:3080/predict"

    payload = {
        "data": data
    }

    response = requests.post(url, json=payload)

    if response.status_code == 200:
        print("Request was successful.")
        print(response.json())

        from pymongo import MongoClient
        mongodb_uri = 'mongodb://root:example@mongodb.kubeflow:27017'
        client = MongoClient(mongodb_uri)
        db = client['mlops-demo']

        progress_collection = db['progress']
        progress_document = {'_id': 'step', 'status': 'verify_endpoint_done'}
        progress_collection.replace_one({'_id': 'step'}, progress_document, upsert=True)

        client.close()
    else:
        raise RuntimeError(f"Request failed with status code: {response.status_code} and Response: {response.text}")
