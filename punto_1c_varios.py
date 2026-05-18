import boto3

s3 = boto3.client('s3')

bucket_name = 'user-jfgb-ueia-so'

files = [
    ('texto1.txt', 'texto1.txt'),
    ('texto2.txt', 'texto2.txt'),
    ('texto3.txt', 'texto3.txt'),
]

for local_path, s3_key in files:
    s3.upload_file('files/' + local_path, bucket_name, 'textos/' + s3_key)

print("uploads complete")