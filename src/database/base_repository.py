from database.client import DatabaseClient

class BaseRepository:

    def __init__(self):
        self.db = DatabaseClient.get_client()