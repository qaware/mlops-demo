from kfp.v2.dsl import Output, InputPath, component, Dataset, Artifact, Model


@component(base_image='python:3.11', packages_to_install=['tensorflow', 'matplotlib', 'pymongo', 'mlflow', 'boto3'])
def train(data_path: str, bucket_name: str, storage_type: str, train_data: InputPath(Dataset),
          train_labels: InputPath(Artifact), tokenizer_path: InputPath(Artifact),
          trained_model: Output[Model]):
    # func_to_container_op requires packages to be imported inside the function.
    import pickle

    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import Embedding, GlobalAveragePooling1D, Dense

    import numpy as np

    import mlflow
    import os

    os.environ["AWS_ACCESS_KEY_ID"] = "test"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "test"
    os.environ["AWS_DEFAULT_REGION"] = "eu-central-1"
    os.environ["MLFLOW_S3_ENDPOINT_URL"] = "http://s3-bucket.kubeflow:4566/"

    # Keras 3 needs to have .keras file endings
    trained_model.uri = trained_model.uri + ".keras"

    with open(train_data, 'rb') as f:
        padded_sequences = pickle.load(f)

    with open(train_labels, 'rb') as f:
        labels = pickle.load(f)

    with open(tokenizer_path, 'rb') as f:
        tokenizer = pickle.load(f)

    mlflow.set_tracking_uri("http://mlflow-service.kubeflow:5000")
    generator = np.random.default_rng()
    experiment_name = "mlops_demo_" + str(generator.random())
    mlflow.create_experiment(experiment_name)
    mlflow.set_experiment(experiment_name)
    mlflow.tensorflow.autolog()

    # Define the model
    model = Sequential()
    model.add(Embedding(input_dim=len(tokenizer.word_index) + 1, output_dim=16,
                        input_length=len(padded_sequences[0])))  # Adjust input_dim and output_dim
    model.add(GlobalAveragePooling1D())
    model.add(Dense(1, activation='sigmoid'))  # Single output neuron with sigmoid for binary classification

    # Compile the model
    model.compile(loss='binary_crossentropy', optimizer='adam', metrics=['accuracy'])

    labels = np.array(labels)

    # Train the model
    with mlflow.start_run() as run:
        model.fit(padded_sequences, labels, epochs=20, steps_per_epoch=20)
        mlflow.tensorflow.log_model(
            model=model,
            artifact_path="mlflow",
            registered_model_name="mlops-demo",
        )

    # Save the model to the designated
    model.save(trained_model.path)

    def store_data_gcp():
        from google.cloud import storage
        import json
        import re

        client = storage.Client()
        bucket = client.bucket(bucket_name)

        with open('tmp.json', 'w', encoding='utf-8') as f:
            json.dump({'progress': 'train_done'}, f, ensure_ascii=False, indent=4)

        path = re.findall(r'gs://[a-zA-Z-]*/\s*([^\n\r]*)', data_path)
        target_blob = bucket.blob(f'{path.pop()}api/progress.json')

        with open('tmp.json', 'r') as f:
            target_blob.upload_from_file(f)

    def store_data_mongodb():
        from pymongo import MongoClient
        mongodb_uri = 'mongodb://root:example@mongodb:27017'
        client = MongoClient(mongodb_uri)
        db = client['mlops-demo']

        progress_collection = db['progress']
        progress_document = {'_id': 'step', 'status': 'train_done'}
        progress_collection.replace_one({'_id': 'step'}, progress_document, upsert=True)

        client.close()

    if storage_type == 'mongodb':
        store_data_mongodb()
    elif storage_type == 'gcp':
        store_data_gcp()
