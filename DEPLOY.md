# Streamlit Community Cloud Deploy Talimatları

## GitHub Repository Oluşturma

1. GitHub'da yeni bir repository oluşturun:
   - Repository adı: `StoryStem` (veya istediğiniz bir isim)
   - Public veya Private seçin
   - README, .gitignore, license eklemeyin (zaten var)

2. Terminal'de şu komutları çalıştırın:

```bash
cd /Users/zeynepsari/Projects/Tubitak

# GitHub repository'yi remote olarak ekle
git remote add origin https://github.com/sarizeys/StoryStem.git

# Veya SSH kullanıyorsanız:
# git remote add origin git@github.com:sarizeys/StoryStem.git

# Branch'i main olarak ayarla
git branch -M main

# GitHub'a push et
git push -u origin main
```

## Streamlit Cloud Deploy

1. https://share.streamlit.io adresine gidin
2. "New app" butonuna tıklayın
3. GitHub hesabınızı bağlayın
4. Repository: `sarizeys/StoryStem` seçin
5. Branch: `main` seçin
6. Main file path: `app.py` yazın
7. "Deploy!" butonuna tıklayın

## Önemli Notlar

⚠️ **MySQL Veritabanı**: Streamlit Cloud'da MySQL kullanamazsınız. Bunun yerine:
- SQLite kullanabilirsiniz (daha basit)
- Veya Streamlit Cloud Secrets ile harici bir MySQL servisi bağlayabilirsiniz

⚠️ **Model Dosyaları**: Büyük model dosyaları GitHub'a yüklenmeyecek (.gitignore'da). 
   Alternatifler:
   - Model dosyalarını HuggingFace Hub'a yükleyin
   - Veya Streamlit Cloud Secrets ile harici storage kullanın

## Hızlı SQLite Dönüşümü

Eğer SQLite kullanmak isterseniz, `database.py` dosyasını SQLite için güncelleyebiliriz.

