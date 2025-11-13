import boto3
import os
from typing import Dict, Any, Optional
from botocore.exceptions import ClientError, NoCredentialsError
from app.services.storage.base_storage import BaseStorageService
from app.core.config import settings
from app.constants.error_types import ERROR_FILE_STORAGE_ERROR
from app.utils.response_handler import create_error_response
import uuid

class S3StorageService(BaseStorageService):
    """
    S3 storage service for file uploads and management.
    
    This service handles file operations using Amazon S3 as the storage backend.
    """
    
    def __init__(self):
        """
        Initialize S3 storage service with configuration from settings.
        """
        self.aws_access_key_id = settings.aws_access_key_id
        self.aws_secret_access_key = settings.aws_secret_access_key
        self.aws_region = settings.aws_region
        self.s3_bucket_name = settings.s3_bucket_name
        self.s3_folder_prefix = settings.s3_folder_prefix
        
        if not all([self.aws_access_key_id, self.aws_secret_access_key, self.aws_region, self.s3_bucket_name]):
            raise ValueError("S3 configuration is incomplete. Please check your environment variables.")
        
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=self.aws_access_key_id,
            aws_secret_access_key=self.aws_secret_access_key,
            region_name=self.aws_region
        )
    
    async def upload_file(self, file_content: bytes, filename: str, folder: str = "") -> Dict[str, Any]:
        """
        Upload a file to S3 bucket.
        
        Args:
            file_content: The file content as bytes
            filename: The name of the file
            folder: Optional folder path to store the file in
            
        Returns:
            Dict containing upload result with file path and metadata
            
        Raises:
            Exception: If upload fails
        """
        try:
            # Generate unique filename to avoid conflicts
            file_extension = os.path.splitext(filename)[1]
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            
            # Construct the S3 key (path)
            if folder:
                s3_key = f"{self.s3_folder_prefix}/{folder}/{unique_filename}"
            else:
                s3_key = f"{self.s3_folder_prefix}/{unique_filename}"
            
            # Upload file to S3
            self.s3_client.put_object(
                Bucket=self.s3_bucket_name,
                Key=s3_key,
                Body=file_content,
                ContentType=self._get_content_type(filename)
            )
            
            return {
                "success": True,
                "file_path": s3_key,
                "original_filename": filename,
                "stored_filename": unique_filename,
                "bucket": self.s3_bucket_name,
                "size": len(file_content)
            }
            
        except NoCredentialsError:
            return create_error_response(
                ERROR_FILE_STORAGE_ERROR,
                "AWS credentials not found. Please check your configuration."
            )
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            return create_error_response(
                ERROR_FILE_STORAGE_ERROR,
                f"S3 upload failed: {error_code} - {error_message}"
            )
        except Exception as e:
            return create_error_response(
                ERROR_FILE_STORAGE_ERROR,
                f"Unexpected error during S3 upload: {str(e)}"
            )
    
    async def delete_file(self, file_path: str) -> bool:
        """
        Delete a file from S3 bucket.
        
        Args:
            file_path: The S3 key of the file to delete
            
        Returns:
            bool: True if deletion was successful, False otherwise
        """
        try:
            self.s3_client.delete_object(
                Bucket=self.s3_bucket_name,
                Key=file_path
            )
            return True
        except ClientError as e:
            print(f"Error deleting file from S3: {e}")
            return False
        except Exception as e:
            print(f"Unexpected error during S3 file deletion: {e}")
            return False
    
    async def get_file_url(self, file_path: str) -> Optional[str]:
        """
        Get a presigned URL to access the file from S3.
        
        Args:
            file_path: The S3 key of the file
            
        Returns:
            Optional[str]: Presigned URL to access the file, or None if not available
        """
        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.s3_bucket_name, 'Key': file_path},
                ExpiresIn=3600  # URL expires in 1 hour
            )
            return url
        except ClientError as e:
            print(f"Error generating presigned URL: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error generating presigned URL: {e}")
            return None
    
    async def file_exists(self, file_path: str) -> bool:
        """
        Check if a file exists in S3 bucket.
        
        Args:
            file_path: The S3 key of the file to check
            
        Returns:
            bool: True if file exists, False otherwise
        """
        try:
            self.s3_client.head_object(Bucket=self.s3_bucket_name, Key=file_path)
            return True
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                return False
            print(f"Error checking file existence in S3: {e}")
            return False
        except Exception as e:
            print(f"Unexpected error checking file existence in S3: {e}")
            return False
    
    def _get_content_type(self, filename: str) -> str:
        """
        Get content type based on file extension.
        
        Args:
            filename: The name of the file
            
        Returns:
            str: MIME content type
        """
        extension = os.path.splitext(filename)[1].lower()
        content_types = {
            '.txt': 'text/plain',
            '.pdf': 'application/pdf',
            '.doc': 'application/msword',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            '.xls': 'application/vnd.ms-excel',
            '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            '.ppt': 'application/vnd.ms-powerpoint',
            '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.gif': 'image/gif',
            '.bmp': 'image/bmp',
            '.svg': 'image/svg+xml',
            '.zip': 'application/zip',
            '.rar': 'application/x-rar-compressed',
            '.json': 'application/json',
            '.xml': 'application/xml',
            '.csv': 'text/csv'
        }
        return content_types.get(extension, 'application/octet-stream')
    
    async def download_file(self, file_path: str) -> Optional[bytes]:
        """
        Download file content from S3 bucket.
        
        Args:
            file_path: The S3 key of the file to download
            
        Returns:
            Optional[bytes]: File content as bytes, or None if file not found
        """
        try:
            response = self.s3_client.get_object(
                Bucket=self.s3_bucket_name,
                Key=file_path
            )
            print("-------response---------", response)
            return response['Body'].read()
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchKey':
                print(f"File not found in S3: {file_path}")
                return None
            print(f"Error downloading file from S3: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error during S3 file download: {e}")
            return None