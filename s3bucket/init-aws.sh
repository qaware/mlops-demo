#!/usr/bin/env bash
echo "Creating S3 Bucket"
awslocal s3api create-bucket --bucket mlflow --create-bucket-configuration LocationConstraint=eu-central-1