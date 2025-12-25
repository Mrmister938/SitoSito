# app/storage/supabase.py
from supabase import create_client, Client
from app.config import settings
import datetime


class SupabaseStorage:
    def __init__(self):
        if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
            raise ValueError("Supabase credentials missing in .env")

        self.client: Client = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_KEY
        )

    # ----------------------------
    # UPLOAD FILE
    # ----------------------------
    def upload_file(self, bucket: str, file_path: str, file_bytes: bytes) -> str:
        """
        Carica un file in Supabase.
        Ritorna il path interno del file.
        """
        response = self.client.storage.from_(bucket).upload(
            file_path,
            file_bytes,
            {"cacheControl": "3600", "upsert": False}
        )

        if response.get("error"):
            raise Exception(response["error"])

        return file_path

    # ----------------------------
    # URL FIRMATO
    # ----------------------------
    def get_signed_url(self, bucket: str, file_path: str, expires_in=60 * 60 * 24):
        """
        Genera un URL firmato valido per X secondi (default 24h).
        Lo useremo per far scaricare le registrazioni.
        """
        res = self.client.storage.from_(bucket).create_signed_url(
            file_path, expires_in
        )
        return res.get("signedURL")

    # ----------------------------
    # DELETE FILE
    # ----------------------------
    def delete_file(self, bucket: str, file_path: str):
        """
        Elimina un file da Supabase Storage.
        """
        res = self.client.storage.from_(bucket).remove([file_path])
        if res and isinstance(res, list) and len(res) > 0 and res[0].get("error"):
            raise Exception(res[0]["error"])

        return True


supabase_storage = SupabaseStorage()
