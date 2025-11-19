"""
MySQL Database Connection and Operations
"""

import mysql.connector
from mysql.connector import Error
import hashlib
import os
from datetime import datetime
from typing import Optional, List, Dict, Tuple

class Database:
    def __init__(self, host='localhost', user='root', password='', database='StoryStem'):
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.connection = None
    
    def connect(self):
        """Veritabanına bağlan"""
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database
            )
            return True
        except Error as e:
            print(f"Veritabanı bağlantı hatası: {e}")
            return False
    
    def disconnect(self):
        """Veritabanı bağlantısını kapat"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
    
    def execute_query(self, query: str, params: Tuple = None) -> Optional[List[Dict]]:
        """Sorgu çalıştır ve sonuçları döndür"""
        if not self.connection or not self.connection.is_connected():
            if not self.connect():
                return None
        
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(query, params or ())
            
            if query.strip().upper().startswith('SELECT'):
                result = cursor.fetchall()
            else:
                self.connection.commit()
                result = cursor.rowcount
            
            cursor.close()
            return result
        except Error as e:
            print(f"Sorgu hatası: {e}")
            self.connection.rollback()
            return None
    
    def create_tables(self):
        """Veritabanı tablolarını oluştur"""
        queries = [
            """
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(100) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS children (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                child_name VARCHAR(255) NOT NULL,
                storage_type ENUM('temporary', 'permanent') DEFAULT 'permanent',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS files (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                child_id INT,
                filename VARCHAR(255) NOT NULL,
                file_path VARCHAR(500) NOT NULL,
                file_size INT NOT NULL,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (child_id) REFERENCES children(id) ON DELETE CASCADE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS predictions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                file_id INT NOT NULL,
                story_type VARCHAR(100) NOT NULL,
                prediction INT NOT NULL,
                confidence FLOAT,
                model_type VARCHAR(50) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (file_id) REFERENCES files(id) ON DELETE CASCADE
            )
            """
        ]
        
        for query in queries:
            self.execute_query(query)
    
    def hash_password(self, password: str) -> str:
        """Şifreyi hashle"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def create_user(self, username: str, password: str) -> bool:
        """Yeni kullanıcı oluştur"""
        hashed_password = self.hash_password(password)
        query = "INSERT INTO users (username, password) VALUES (%s, %s)"
        result = self.execute_query(query, (username, hashed_password))
        return result is not None
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict]:
        """Kullanıcı doğrulama"""
        hashed_password = self.hash_password(password)
        query = "SELECT * FROM users WHERE username = %s AND password = %s"
        result = self.execute_query(query, (username, hashed_password))
        return result[0] if result and len(result) > 0 else None
    
    def get_all_users(self) -> List[Dict]:
        """Tüm kullanıcıları getir"""
        query = "SELECT id, username, created_at FROM users ORDER BY created_at DESC"
        result = self.execute_query(query)
        return result if result else []
    
    def get_user_files(self, user_id: int, child_id: Optional[int] = None) -> List[Dict]:
        """Kullanıcının dosyalarını getir"""
        if child_id:
            query = """
                SELECT id, filename, file_path, file_size, uploaded_at 
                FROM files 
                WHERE user_id = %s AND child_id = %s
                ORDER BY uploaded_at DESC
            """
            result = self.execute_query(query, (user_id, child_id))
        else:
            query = """
                SELECT id, filename, file_path, file_size, uploaded_at 
                FROM files 
                WHERE user_id = %s 
                ORDER BY uploaded_at DESC
            """
            result = self.execute_query(query, (user_id,))
        return result if result else []
    
    def create_child(self, user_id: int, child_name: str, storage_type: str = 'permanent') -> Optional[int]:
        """Yeni çocuk kaydı oluştur"""
        query = "INSERT INTO children (user_id, child_name, storage_type) VALUES (%s, %s, %s)"
        result = self.execute_query(query, (user_id, child_name, storage_type))
        if result:
            query_id = "SELECT LAST_INSERT_ID() as id"
            id_result = self.execute_query(query_id)
            return id_result[0]['id'] if id_result else None
        return None
    
    def get_user_children(self, user_id: int) -> List[Dict]:
        """Kullanıcının çocuklarını getir"""
        query = """
            SELECT id, child_name, storage_type, created_at 
            FROM children 
            WHERE user_id = %s 
            ORDER BY created_at DESC
        """
        result = self.execute_query(query, (user_id,))
        return result if result else []
    
    def get_child(self, child_id: int, user_id: int) -> Optional[Dict]:
        """Çocuk bilgisini getir"""
        query = "SELECT * FROM children WHERE id = %s AND user_id = %s"
        result = self.execute_query(query, (child_id, user_id))
        return result[0] if result and len(result) > 0 else None
    
    def delete_child(self, child_id: int, user_id: int) -> bool:
        """Çocuk kaydını sil (CASCADE ile dosyalar da silinir)"""
        query = "DELETE FROM children WHERE id = %s AND user_id = %s"
        result = self.execute_query(query, (child_id, user_id))
        return result is not None
    
    def save_file(self, user_id: int, filename: str, file_path: str, file_size: int, child_id: Optional[int] = None) -> Optional[int]:
        """Dosya bilgisini veritabanına kaydet"""
        query = """
            INSERT INTO files (user_id, child_id, filename, file_path, file_size) 
            VALUES (%s, %s, %s, %s, %s)
        """
        result = self.execute_query(query, (user_id, child_id, filename, file_path, file_size))
        if result:
            # Son eklenen ID'yi al
            query_id = "SELECT LAST_INSERT_ID() as id"
            id_result = self.execute_query(query_id)
            return id_result[0]['id'] if id_result else None
        return None
    
    def delete_file(self, file_id: int, user_id: int) -> bool:
        """Dosyayı veritabanından sil"""
        # Önce dosya yolunu al
        query = "SELECT file_path FROM files WHERE id = %s AND user_id = %s"
        result = self.execute_query(query, (file_id, user_id))
        
        if result:
            file_path = result[0]['file_path']
            # Dosyayı diskten sil
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except Exception as e:
                    print(f"Dosya silme hatası: {e}")
            
            # Veritabanından sil
            query = "DELETE FROM files WHERE id = %s AND user_id = %s"
            result = self.execute_query(query, (file_id, user_id))
            return result is not None
        return False
    
    def save_prediction(self, file_id: int, story_type: str, prediction: int, 
                       confidence: float, model_type: str) -> bool:
        """Tahmin sonucunu kaydet"""
        query = """
            INSERT INTO predictions (file_id, story_type, prediction, confidence, model_type)
            VALUES (%s, %s, %s, %s, %s)
        """
        result = self.execute_query(query, (file_id, story_type, prediction, confidence, model_type))
        return result is not None
    
    def get_file_predictions(self, file_id: int) -> List[Dict]:
        """Dosyanın tahmin sonuçlarını getir"""
        query = """
            SELECT story_type, prediction, confidence, model_type, created_at
            FROM predictions
            WHERE file_id = %s
            ORDER BY created_at DESC
        """
        result = self.execute_query(query, (file_id,))
        return result if result else []

