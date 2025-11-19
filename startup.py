"""
Database Setup Script
"""

import mysql.connector
from mysql.connector import Error
from database import Database

def create_database():
    """Veritabanını oluştur"""
    try:
        # Önce veritabanı olmadan bağlan
        connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password=''  # Şifrenizi buraya girin
        )
        
        cursor = connection.cursor()
        cursor.execute("CREATE DATABASE IF NOT EXISTS StoryStem")
        print("✅ Veritabanı oluşturuldu: StoryStem")
        
        cursor.close()
        connection.close()
        
        return True
    except Error as e:
        print(f"❌ Veritabanı oluşturma hatası: {e}")
        return False

def setup_database():
    """Veritabanını kur"""
    print("="*60)
    print("StoryStem Veritabanı Kurulumu")
    print("="*60)
    
    # Veritabanını oluştur
    if not create_database():
        return False
    
    # Tabloları oluştur
    db = Database()
    if db.connect():
        print("\n📊 Tablolar oluşturuluyor...")
        db.create_tables()
        print("✅ Tablolar oluşturuldu")
        
        # Varsayılan kullanıcı oluştur
        print("\n👤 Varsayılan kullanıcı kontrol ediliyor...")
        existing_user = db.authenticate_user("zeynep", "zeynep")
        if not existing_user:
            db.create_user("zeynep", "zeynep")
            print("✅ Varsayılan kullanıcı oluşturuldu (zeynep/zeynep)")
        else:
            print("ℹ️  Varsayılan kullanıcı zaten mevcut")
        
        db.disconnect()
        print("\n" + "="*60)
        print("✅ Kurulum tamamlandı!")
        print("="*60)
        return True
    else:
        print("❌ Veritabanına bağlanılamadı!")
        print("\nLütfen MySQL'in çalıştığından emin olun:")
        print("  macOS: brew services start mysql")
        print("  Linux: sudo systemctl start mysql")
        return False

if __name__ == "__main__":
    setup_database()

