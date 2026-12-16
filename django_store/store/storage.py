import mimetypes
import os
from urllib.parse import quote

from django.core.exceptions import ImproperlyConfigured
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage, Storage, storages
from django.urls import reverse
from django.utils.deconstruct import deconstructible


@deconstructible
class VercelBlobStorage(Storage):
    def __init__(
        self,
        access="public",
        store_id_env="PUBLIC_BLOB_STORE_ID",
        token_env="PUBLIC_BLOB_READ_WRITE_TOKEN",
    ):
        self.access = access
        self.store_id_env = store_id_env
        self.token_env = token_env

    def _environment_value(self, name):
        value = os.environ.get(name, "").strip()
        if value or self.access != "public":
            return value

        fallback_names = {
            "PUBLIC_BLOB_STORE_ID": "BLOB_STORE_ID",
            "PUBLIC_BLOB_READ_WRITE_TOKEN": "BLOB_READ_WRITE_TOKEN",
        }
        fallback_name = fallback_names.get(name)
        return os.environ.get(fallback_name, "").strip() if fallback_name else ""

    def _blob_call(self, method_name, *args, **kwargs):
        from vercel import blob
        from vercel.api import session

        store_id = self._environment_value(self.store_id_env)
        if not store_id:
            raise ImproperlyConfigured(
                f"Set {self.store_id_env} to use Vercel Blob storage."
            )

        token = os.environ.get("VERCEL_OIDC_TOKEN", "").strip()
        if token:
            credentials = blob.BlobCredentials(
                token=token,
                store_id=store_id,
                kind=blob.CredentialKind.OIDC,
            )
        else:
            token = self._environment_value(self.token_env)
            if not token:
                raise ImproperlyConfigured(
                    f"Connect the Blob store or set {self.token_env}."
                )
            credentials = blob.BlobCredentials(
                token=token,
                store_id=store_id,
            )

        options = blob.sync.SyncBlobServiceOptions(
            credentials_factory=lambda: credentials
        )
        with session(service_options=[options]):
            return getattr(blob.sync, method_name)(*args, **kwargs)

    def _open(self, name, mode="rb"):
        if mode not in ("rb", "r"):
            raise ValueError("Vercel Blob files can only be opened for reading.")
        result = self._blob_call("get_blob", name, access=self.access)
        return ContentFile(result.body, name=name)

    def _save(self, name, content):
        content.seek(0)
        content_type = getattr(content, "content_type", None)
        if not content_type:
            content_type = mimetypes.guess_type(name)[0]
        result = self._blob_call(
            "put_blob",
            name,
            content,
            access=self.access,
            content_length=content.size,
            content_type=content_type,
            add_random_suffix=True,
        )
        return result.pathname

    def delete(self, name):
        self._blob_call("delete_blob", name)

    def exists(self, name):
        from vercel import blob

        try:
            self._blob_call("head_blob", name)
        except blob.BlobNotFoundError:
            return False
        return True

    def url(self, name):
        if self.access != "public":
            raise ValueError("Private Blob files must be served by an authorized view.")
        store_id = self._environment_value(self.store_id_env)
        if not store_id:
            raise ImproperlyConfigured(
                f"Set {self.store_id_env} to use Vercel Blob storage."
            )
        store_id = store_id.removeprefix("store_")
        return (
            f"https://{store_id}.public.blob.vercel-storage.com/"
            f"{quote(name, safe='/')}"
        )


@deconstructible
class PrivateVercelBlobStorage(VercelBlobStorage):
    def __init__(
        self,
        access="private",
        store_id_env="PRIVATE_BLOB_STORE_ID",
        token_env="PRIVATE_BLOB_READ_WRITE_TOKEN",
    ):
        super().__init__(access, store_id_env, token_env)

    def url(self, name):
        return reverse("payment_proof_file", kwargs={"path": name})


@deconstructible
class PrivateFileSystemStorage(FileSystemStorage):
    def url(self, name):
        return reverse("payment_proof_file", kwargs={"path": name})


def private_payment_storage():
    return storages["private_media"]
