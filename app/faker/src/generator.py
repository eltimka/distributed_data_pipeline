import os
import uuid
from datetime import datetime
from io import BytesIO
import boto3
from botocore.client import Config
from faker import Faker
import pyarrow as pa
import pyarrow.parquet as pq
fake = Faker()
# Config from environment
S3_ENDPOINT = os.getenv("S3_ENDPOINT", "http://s3api.home.thgsn.net")
S3_ACCESS_KEY = os.getenv("S3_ACCESS_KEY")
S3_SECRET_KEY = os.getenv("S3_SECRET_KEY")
S3_BUCKET = os.getenv("S3_BUCKET", "faker")
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "1000"))
def generate_property() -> dict:
    return {
        "id": str(uuid.uuid4()),
        "address": fake.street_address(),
        "city": fake.city(),
        "state": fake.state_abbr(),
        "zip_code": fake.zipcode(),
        "price": fake.random_int(min=100000, max=2000000, step=5000),
        "bedrooms": fake.random_int(min=1, max=6),
        "bathrooms": fake.random_int(min=1, max=4),
        "sqft": fake.random_int(min=500, max=5000, step=100),
        "lot_size": round(fake.random.uniform(0.1, 2.0), 2),
        "year_built": fake.random_int(min=1950, max=2024),
        "property_type": fake.random_element(
            ["single_family", "condo", "townhouse", "multi_family"]
        ),
        "status": fake.random_element(["active", "pending", "sold"]),
        "listed_date": fake.date_between(start_date="-90d", end_date="today").isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }
def generate_batch(size: int) -> list:
    return [generate_property() for _ in range(size)]
def upload_to_s3(data: list, s3_client, bucket: str) -> str:
    table = pa.Table.from_pylist(data)
    buffer = BytesIO()
    pq.write_table(table, buffer)
    buffer.seek(0)
    timestamp = datetime.utcnow().strftime("%Y/%m/%d/%H%M%S")
    key = f"properties/{timestamp}_{uuid.uuid4().hex[:8]}.parquet"
    s3_client.upload_fileobj(buffer, bucket, key)
    print(f"Uploaded {len(data)} records to s3://{bucket}/{key}")
    return key
def main():
    s3_client = boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=S3_ACCESS_KEY,
        aws_secret_access_key=S3_SECRET_KEY,
        config=Config(signature_version="s3v4"),
    )
    try:
        s3_client.head_bucket(Bucket=S3_BUCKET)
    except Exception:
        s3_client.create_bucket(Bucket=S3_BUCKET)
        print(f"Created bucket: {S3_BUCKET}")
    data = generate_batch(BATCH_SIZE)
    upload_to_s3(data, s3_client, S3_BUCKET)
    print(f"Generated {BATCH_SIZE} properties")
if __name__ == "__main__":
    main()
    