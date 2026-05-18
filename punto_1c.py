import boto3

s3 = boto3.client('s3')

file_path = '../test.py'
bucket_name = 'user-jfgb-ueia-so'
object_name = 'test_from_boto.py' 

s3.upload_file(file_path, bucket_name, object_name)

print("Upload complete")