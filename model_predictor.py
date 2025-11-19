"""
Model Loading and Prediction Module
"""

import os
import joblib
import pandas as pd
import re
import nltk
from nltk.corpus import stopwords
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import numpy as np
from typing import Dict, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

# NLTK stopwords
import ssl
try:
    _create_unverified_https_context = ssl._create_unverified_context
except AttributeError:
    pass
else:
    ssl._create_default_https_context = _create_unverified_https_context

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords', quiet=True)

# Veri hazırlama fonksiyonları (train_and_save_best_model.py'den)
def get_child_dialogue(text):
    """Çocuğun konuşmalarını çıkarır"""
    if pd.isna(text):
        return ""
    cleaned_text = re.sub(r'^T:.*$', '', str(text), flags=re.MULTILINE)
    child_dialogue = [line.strip() for line in cleaned_text.split('\n') if line.startswith('Ç:')]
    return ' '.join(child_dialogue)

def remove_stopwords(text, stop_words_set):
    """Stopwordleri kaldırır"""
    if pd.isna(text) or text == "":
        return ""
    words = str(text).split()
    filtered_words = [word for word in words if word.lower() not in stop_words_set]
    return ' '.join(filtered_words)

def data_prep(text):
    """Veri ön işleme"""
    if pd.isna(text):
        return ""
    
    # Çocuk diyaloglarını çıkar
    text = get_child_dialogue(text)
    
    # Küçük harfe çevir
    text = str(text).lower()
    
    # Özel karakterleri ve sayıları kaldır
    text = re.sub(r'[^a-zçğıöşü\s]', '', text)
    
    # Stopwords
    try:
        stop_words = set(stopwords.words('turkish'))
    except:
        try:
            stop_words = set(stopwords.words('english'))
        except:
            stop_words = {'ve', 'ile', 'bir', 'bu', 'şu', 'o', 'de', 'da', 'ki', 'mi', 'mı', 'mu', 'mü'}
    
    text = remove_stopwords(text, stop_words)
    
    # Fazla boşlukları temizle
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text

class ModelPredictor:
    def __init__(self, base_path="best_models"):
        self.base_path = base_path
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.stories = ["Spilled Juice", "Scary Figure", "Hurt Knee", "Departure", "Reunion"]
        self.loaded_models = {}  # Cache için
    
    def load_ml_model(self, story: str) -> Optional[Dict]:
        """Geleneksel ML modelini yükle"""
        model_dir = f"{self.base_path}/{story}"
        
        if not os.path.exists(model_dir):
            return None
        
        try:
            model = joblib.load(f"{model_dir}/model.pkl")
            vectorizer = joblib.load(f"{model_dir}/vectorizer.pkl")
            pca = joblib.load(f"{model_dir}/pca.pkl")
            model_info = joblib.load(f"{model_dir}/model_info.pkl")
            
            return {
                'model': model,
                'vectorizer': vectorizer,
                'pca': pca,
                'model_info': model_info,
                'type': 'ml'
            }
        except Exception as e:
            print(f"ML model yükleme hatası ({story}): {e}")
            return None
    
    def load_transformer_model(self, story: str) -> Optional[Dict]:
        """Transformer (CONVBERT) modelini yükle"""
        model_dir = f"{self.base_path}/{story}_CONVBERT_pickle"
        
        if not os.path.exists(model_dir):
            return None
        
        try:
            model = joblib.load(f"{model_dir}/model.pkl")
            tokenizer = joblib.load(f"{model_dir}/tokenizer.pkl")
            model_info = joblib.load(f"{model_dir}/model_info.pkl")
            
            # Model'i eval moduna al
            model.eval()
            model = model.to(self.device)
            
            return {
                'model': model,
                'tokenizer': tokenizer,
                'model_info': model_info,
                'type': 'transformer'
            }
        except Exception as e:
            print(f"Transformer model yükleme hatası ({story}): {e}")
            return None
    
    def predict_ml(self, text: str, story: str) -> Optional[Tuple[int, float]]:
        """Geleneksel ML modeli ile tahmin yap"""
        # Model yükle (cache'den veya diskten)
        cache_key = f"{story}_ml"
        if cache_key not in self.loaded_models:
            model_data = self.load_ml_model(story)
            if not model_data:
                return None
            self.loaded_models[cache_key] = model_data
        else:
            model_data = self.loaded_models[cache_key]
        
        # Veri ön işleme
        processed_text = data_prep(text)
        
        if not processed_text or processed_text == "":
            return None
        
        try:
            # TF-IDF
            X_tfidf = model_data['vectorizer'].transform([processed_text])
            
            # PCA
            X_pca = model_data['pca'].transform(X_tfidf.toarray())
            
            # Tahmin
            prediction = model_data['model'].predict(X_pca)[0]
            
            # Olasılık (eğer varsa)
            if hasattr(model_data['model'], 'predict_proba'):
                probabilities = model_data['model'].predict_proba(X_pca)[0]
                confidence = float(max(probabilities))
            else:
                confidence = 1.0
            
            return (int(prediction), confidence)
        except Exception as e:
            print(f"ML tahmin hatası ({story}): {e}")
            return None
    
    def predict_transformer(self, text: str, story: str) -> Optional[Tuple[int, float]]:
        """Transformer modeli ile tahmin yap"""
        # Model yükle (cache'den veya diskten)
        cache_key = f"{story}_transformer"
        if cache_key not in self.loaded_models:
            model_data = self.load_transformer_model(story)
            if not model_data:
                return None
            self.loaded_models[cache_key] = model_data
        else:
            model_data = self.loaded_models[cache_key]
        
        # Veri ön işleme (transformer için basit temizleme)
        processed_text = str(text).strip()
        
        if not processed_text or processed_text == "":
            return None
        
        try:
            # Tokenize
            tokenizer = model_data['tokenizer']
            inputs = tokenizer(
                processed_text,
                truncation=True,
                padding=True,
                max_length=512,
                return_tensors='pt'
            )
            
            # Cihaza taşı
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # Tahmin
            model = model_data['model']
            with torch.no_grad():
                outputs = model(**inputs)
                logits = outputs.logits
                probabilities = torch.softmax(logits, dim=-1)
                prediction = torch.argmax(logits, dim=-1).item()
                confidence = float(probabilities[0][prediction].item())
            
            return (int(prediction), confidence)
        except Exception as e:
            print(f"Transformer tahmin hatası ({story}): {e}")
            return None
    
    def predict(self, text: str, story: str, model_type: str = 'best') -> Optional[Dict]:
        """
        Tahmin yap
        
        Args:
            text: Tahmin edilecek metin
            story: Hikaye tipi
            model_type: 'ml', 'transformer', veya 'best'
        
        Returns:
            Dict: {'prediction': int, 'confidence': float, 'model_type': str, 'model_info': dict}
        """
        if story not in self.stories:
            return None
        
        # Model tipine göre tahmin yap
        if model_type == 'ml':
            result = self.predict_ml(text, story)
            model_type_used = 'ml'
        elif model_type == 'transformer':
            result = self.predict_transformer(text, story)
            model_type_used = 'transformer'
        else:  # 'best' - en iyi modeli kullan
            # Önce transformer'ı dene (genellikle daha iyi)
            result = self.predict_transformer(text, story)
            model_type_used = 'transformer'
            
            # Transformer yoksa ML kullan
            if result is None:
                result = self.predict_ml(text, story)
                model_type_used = 'ml'
        
        if result is None:
            return None
        
        prediction, confidence = result
        
        # Model bilgilerini al
        if model_type_used == 'ml':
            model_data = self.load_ml_model(story)
            model_info = model_data['model_info'] if model_data else {}
        else:
            model_data = self.load_transformer_model(story)
            model_info = model_data['model_info'] if model_data else {}
        
        return {
            'prediction': prediction,
            'confidence': confidence,
            'model_type': model_type_used,
            'model_info': model_info,
            'label': 'Secure' if prediction == 1 else 'Insecure'
        }

