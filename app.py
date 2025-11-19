"""
StoryStem - Multi-user Streamlit Application with ML Model Integration
"""

import streamlit as st
import os
from datetime import datetime
from database import Database
from model_predictor import ModelPredictor
import pandas as pd

# Sayfa yapılandırması
st.set_page_config(
    page_title="StoryStem - İstanbul Bilgi Üniversitesi",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Session state başlatma
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'user' not in st.session_state:
    st.session_state.user = None
if 'selected_child' not in st.session_state:
    st.session_state.selected_child = None
if 'db' not in st.session_state:
    st.session_state.db = Database()
if 'predictor' not in st.session_state:
    st.session_state.predictor = ModelPredictor()

# Veri klasörü oluştur
os.makedirs("data", exist_ok=True)
os.makedirs("assets", exist_ok=True)

def display_header():
    """Başlık ve logo göster"""
    # Logo dosyasını kontrol et
    logo_paths = [
        "assets/bilgi_logo.png",
        "assets/bilgi_logo.jpg",
        "assets/logo.png",
        "assets/logo.jpg"
    ]
    
    logo_path = None
    for path in logo_paths:
        if os.path.exists(path):
            logo_path = path
            break
    
    # Başlık ve logo
    col1, col2 = st.columns([1, 4])
    
    with col1:
        if logo_path:
            st.image(logo_path, width=120)
        else:
            st.markdown("""
            <div style="width: 120px; height: 120px; background-color: #e31837; 
                        border-radius: 50%; display: flex; align-items: center; 
                        justify-content: center; color: white; font-weight: bold;">
                BİLGİ
            </div>
            """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <h1 style="margin-top: 0; color: #1a1a1a;">
            📚 StoryStem
        </h1>
        <h3 style="color: #666; margin-top: -10px;">
            İstanbul Bilgi Üniversitesi Psikoloji Departmanı
        </h3>
        """, unsafe_allow_html=True)

def login_page():
    """Giriş sayfası"""
    display_header()
    st.markdown("---")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        with st.form("login_form"):
            st.subheader("Kullanıcı Girişi")
            username = st.text_input("Kullanıcı Adı", value="zeynep")
            password = st.text_input("Şifre", type="password", value="zeynep")
            submit = st.form_submit_button("Giriş Yap", use_container_width=True)
            
            if submit:
                user = st.session_state.db.authenticate_user(username, password)
                if user:
                    st.session_state.authenticated = True
                    st.session_state.user = user
                    st.success(f"Hoş geldiniz, {user['username']}!")
                    st.rerun()
                else:
                    st.error("Kullanıcı adı veya şifre hatalı!")

def children_management_page():
    """Danışan çocuklar yönetim sayfası"""
    user = st.session_state.user
    display_header()
    st.markdown(f"### 👶 Danışan Çocuklar - {user['username']}")
    st.markdown("---")
    
    # Yeni çocuk ekleme
    with st.expander("➕ Yeni Danışan Çocuk Ekle", expanded=False):
        with st.form("create_child_form"):
            col1, col2 = st.columns(2)
            with col1:
                child_name = st.text_input("Çocuk Adı *", placeholder="Örn: Ahmet Yılmaz")
            with col2:
                storage_type = st.selectbox(
                    "Depolama Tipi",
                    ["permanent", "temporary"],
                    format_func=lambda x: "Kalıcı" if x == "permanent" else "Geçici"
                )
            
            create_child = st.form_submit_button("Çocuk Ekle", use_container_width=True)
            
            if create_child:
                if child_name:
                    child_id = st.session_state.db.create_child(user['id'], child_name, storage_type)
                    if child_id:
                        st.success(f"'{child_name}' başarıyla eklendi!")
                        st.rerun()
                    else:
                        st.error("Çocuk eklenemedi!")
                else:
                    st.warning("Lütfen çocuk adı girin.")
    
    # Çocuk listesi
    st.subheader("📋 Danışan Çocuk Listesi")
    children = st.session_state.db.get_user_children(user['id'])
    
    if children:
        for child in children:
            with st.container():
                col1, col2, col3, col4 = st.columns([3, 2, 1, 1])
                
                with col1:
                    st.write(f"**👶 {child['child_name']}**")
                
                with col2:
                    storage_badge = "🟢 Kalıcı" if child['storage_type'] == 'permanent' else "🟡 Geçici"
                    st.write(storage_badge)
                    st.caption(f"📅 {child['created_at']}")
                
                with col3:
                    if st.button("📂 Aç", key=f"open_{child['id']}"):
                        st.session_state.selected_child = child
                        st.rerun()
                
                with col4:
                    if st.button("🗑️ Sil", key=f"delete_{child['id']}"):
                        if st.session_state.db.delete_child(child['id'], user['id']):
                            st.success("Çocuk kaydı silindi!")
                            st.rerun()
                        else:
                            st.error("Silme işlemi başarısız!")
                
                st.markdown("---")
    else:
        st.info("Henüz danışan çocuk eklenmemiş. Yukarıdan yeni çocuk ekleyebilirsiniz.")
    
    # Çıkış butonu
    if st.button("🚪 Çıkış Yap"):
        st.session_state.authenticated = False
        st.session_state.user = None
        st.session_state.selected_child = None
        st.rerun()

def child_detail_page():
    """Çocuk detay sayfası - Transkript yükleme ve model çalıştırma"""
    user = st.session_state.user
    child = st.session_state.selected_child
    
    display_header()
    st.markdown(f"### 📂 {child['child_name']} - Transkriptler")
    
    # Geri dön butonu
    if st.button("⬅️ Geri Dön"):
        st.session_state.selected_child = None
        st.rerun()
    
    st.markdown("---")
    
    # Transkript yükleme
    st.subheader("📤 Yeni Transkript Yükle")
    uploaded_file = st.file_uploader("Transkript Dosyası Seç (.txt)", type=['txt'], key="transcript_uploader")
    
    if uploaded_file is not None:
        # Çocuk klasörü oluştur
        child_dir = f"data/{user['id']}/{child['id']}"
        os.makedirs(child_dir, exist_ok=True)
        
        # Dosyayı kaydet
        file_path = os.path.join(child_dir, uploaded_file.name)
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        # Veritabanına kaydet
        file_size = len(uploaded_file.getbuffer())
        file_id = st.session_state.db.save_file(
            user['id'], 
            uploaded_file.name, 
            file_path, 
            file_size,
            child['id']
        )
        
        if file_id:
            st.success(f"✅ Transkript '{uploaded_file.name}' başarıyla yüklendi!")
            st.rerun()
    
    # Yüklenen transkriptler
    st.markdown("---")
    st.subheader("📁 Yüklenen Transkriptler")
    files = st.session_state.db.get_user_files(user['id'], child['id'])
    
    if files:
        for file in files:
            with st.container():
                # Dosya bilgileri
                col1, col2, col3, col4 = st.columns([3, 2, 1, 1])
                
                with col1:
                    st.write(f"**📄 {file['filename']}**")
                
                with col2:
                    file_size_kb = file['file_size'] / 1024
                    st.write(f"📊 {file_size_kb:.2f} KB")
                    st.caption(f"📅 {file['uploaded_at']}")
                
                with col3:
                    if os.path.exists(file['file_path']):
                        if st.button("👁️ Görüntüle", key=f"view_{file['id']}"):
                            st.session_state[f"view_file_{file['id']}"] = not st.session_state.get(f"view_file_{file['id']}", False)
                
                with col4:
                    if st.button("🗑️ Sil", key=f"delete_{file['id']}"):
                        if st.session_state.db.delete_file(file['id'], user['id']):
                            st.success("Dosya silindi!")
                            st.rerun()
                        else:
                            st.error("Dosya silinemedi!")
                
                # Dosya içeriği görüntüleme
                if st.session_state.get(f"view_file_{file['id']}", False):
                    if os.path.exists(file['file_path']):
                        with open(file['file_path'], 'r', encoding='utf-8') as f:
                            file_content = f.read()
                        st.text_area("📄 Transkript İçeriği", file_content, height=300, key=f"content_{file['id']}")
                
                # Model analizi bölümü
                st.markdown("---")
                with st.expander(f"🔮 Model Analizi: {file['filename']}", expanded=False):
                    if os.path.exists(file['file_path']):
                        with open(file['file_path'], 'r', encoding='utf-8') as f:
                            text_content = f.read()
                        
                        # Story seçimi
                        stories = ["Spilled Juice", "Scary Figure", "Hurt Knee", "Departure", "Reunion"]
                        selected_story = st.selectbox(
                            "Hikaye Tipi Seçin", 
                            stories, 
                            key=f"story_{file['id']}"
                        )
                        
                        # Model tipi
                        model_type = st.radio(
                            "Model Tipi",
                            ["best", "transformer", "ml"],
                            format_func=lambda x: {
                                "best": "En İyi Model (Önerilen)",
                                "transformer": "CONVBERT (Transformer)",
                                "ml": "Geleneksel ML"
                            }[x],
                            key=f"model_type_{file['id']}"
                        )
                        
                        if st.button("🚀 Analiz Et", key=f"analyze_{file['id']}", type="primary"):
                            try:
                                with st.spinner("Model analizi yapılıyor..."):
                                    # Tahmin yap
                                    result = st.session_state.predictor.predict(
                                        text_content, 
                                        selected_story, 
                                        model_type
                                    )
                                    
                                    if result:
                                        # Sonuçları göster
                                        st.markdown("### 📊 Analiz Sonuçları")
                                        
                                        col1, col2, col3 = st.columns(3)
                                        
                                        with col1:
                                            label_color = "🟢" if result['label'] == 'Secure' else "🔴"
                                            st.metric(
                                                "Tahmin",
                                                f"{label_color} {result['label']}",
                                                delta=f"{result['confidence']*100:.1f}% güven"
                                            )
                                        
                                        with col2:
                                            st.metric(
                                                "Model Tipi",
                                                result['model_type'].upper(),
                                                delta=f"F1: {result['model_info'].get('f1_score', 0):.3f}" if result['model_info'] else ""
                                            )
                                        
                                        with col3:
                                            st.metric(
                                                "Hikaye Tipi",
                                                selected_story,
                                                delta="Analiz tamamlandı"
                                            )
                                        
                                        # Detaylı bilgiler
                                        with st.expander("📋 Detaylı Analiz Raporu"):
                                            st.json({
                                                'Prediction': result['prediction'],
                                                'Label': result['label'],
                                                'Confidence': f"{result['confidence']*100:.2f}%",
                                                'Model Type': result['model_type'],
                                                'Story Type': selected_story,
                                                'Model Info': result['model_info']
                                            })
                                        
                                        # Veritabanına kaydet
                                        st.session_state.db.save_prediction(
                                            file['id'],
                                            selected_story,
                                            result['prediction'],
                                            result['confidence'],
                                            result['model_type']
                                        )
                                        
                                        st.success("✅ Analiz tamamlandı ve kaydedildi!")
                                        st.rerun()
                                    else:
                                        st.error("❌ Analiz yapılamadı. Lütfen dosya içeriğini kontrol edin.")
                            except Exception as e:
                                st.error(f"❌ Hata: {str(e)}")
                                st.info("💡 Model yüklenirken bir sorun oluştu. Lütfen daha sonra tekrar deneyin.")
                
                # Geçmiş tahminler
                predictions = st.session_state.db.get_file_predictions(file['id'])
                if predictions:
                    with st.expander(f"📜 Analiz Geçmişi ({len(predictions)})"):
                        pred_df = pd.DataFrame(predictions)
                        pred_df['prediction'] = pred_df['prediction'].map({0: '🔴 Insecure', 1: '🟢 Secure'})
                        pred_df['confidence'] = pred_df['confidence'].apply(lambda x: f"{x*100:.1f}%")
                        pred_df.columns = ['Hikaye', 'Tahmin', 'Güven', 'Model', 'Tarih']
                        st.dataframe(pred_df, use_container_width=True)
                
                st.markdown("---")
    else:
        st.info("ℹ️ Henüz transkript yüklenmemiş. Yukarıdan transkript yükleyebilirsiniz.")

def homepage():
    """Ana sayfa - Kullanıcı yönetimi (sadece admin için)"""
    display_header()
    st.markdown("### Ana Sayfa - Kullanıcı Yönetimi")
    st.markdown("---")
    
    # Yeni kullanıcı oluşturma
    with st.expander("➕ Yeni Kullanıcı Oluştur", expanded=False):
        with st.form("create_user_form"):
            col1, col2 = st.columns(2)
            with col1:
                new_username = st.text_input("Kullanıcı Adı")
            with col2:
                new_password = st.text_input("Şifre", type="password")
            
            create_user = st.form_submit_button("Kullanıcı Oluştur", use_container_width=True)
            
            if create_user:
                if new_username and new_password:
                    if st.session_state.db.create_user(new_username, new_password):
                        st.success(f"Kullanıcı '{new_username}' başarıyla oluşturuldu!")
                        st.rerun()
                    else:
                        st.error("Kullanıcı oluşturulamadı. Kullanıcı adı zaten kullanılıyor olabilir.")
                else:
                    st.warning("Lütfen kullanıcı adı ve şifre girin.")
    
    # Kullanıcı listesi
    st.subheader("👥 Kullanıcılar")
    users = st.session_state.db.get_all_users()
    
    if users:
        for user in users:
            col1, col2, col3 = st.columns([3, 2, 1])
            with col1:
                st.write(f"**{user['username']}**")
            with col2:
                st.write(f"📅 {user['created_at']}")
            with col3:
                if st.button("📂 Aç", key=f"user_{user['id']}"):
                    st.session_state.user = user
                    st.session_state.authenticated = True
                    st.rerun()
            st.markdown("---")
    else:
        st.info("Henüz kullanıcı bulunmuyor. Yukarıdan yeni kullanıcı oluşturun.")


def main():
    """Ana uygulama"""
    # Sidebar
    with st.sidebar:
        # Logo ve başlık
        logo_paths = [
            "assets/bilgi_logo.png",
            "assets/bilgi_logo.jpg",
            "assets/logo.png",
            "assets/logo.jpg"
        ]
        
        logo_path = None
        for path in logo_paths:
            if os.path.exists(path):
                logo_path = path
                break
        
        if logo_path:
            st.image(logo_path, width=100)
        
        st.title("📚 StoryStem")
        st.caption("İstanbul Bilgi Üniversitesi\nPsikoloji Departmanı")
        st.markdown("---")
        
        if st.session_state.authenticated:
            st.success(f"✅ {st.session_state.user['username']}")
            if st.button("🚪 Çıkış Yap"):
                st.session_state.authenticated = False
                st.session_state.user = None
                st.rerun()
        else:
            st.info("Giriş yapın")
        
        st.markdown("---")
        st.markdown("### 📖 Hakkında")
        st.markdown("""
        StoryStem, hikaye transkripsiyonları için 
        makine öğrenmesi tabanlı sınıflandırma 
        uygulamasıdır.
        
        **İstanbul Bilgi Üniversitesi**  
        **Psikoloji Departmanı**
        """)
    
    # Ana içerik
    if not st.session_state.authenticated:
        login_page()
    else:
        if st.session_state.selected_child:
            child_detail_page()
        elif st.session_state.user:
            children_management_page()
        else:
            homepage()

if __name__ == "__main__":
    main()

