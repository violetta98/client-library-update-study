"""drivendataorg/cloudpathlib: read one file from Azure Blob Storage with the client of the project."""
import os

from cloudpathlib import AzureBlobClient

client = AzureBlobClient(connection_string="DefaultEndpointsProtocol=http;AccountName=account;AccountKey=eA==;BlobEndpoint=" + os.environ["SERVICE_URL"] + "/account;")
print(client.CloudPath("az://c/b").exists())
