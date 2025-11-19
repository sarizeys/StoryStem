# StoryStem

Multi-user Streamlit application with MySQL backend for story transcription and file management with ML model integration.

## Features

- **User Authentication**: Login system with default user (zeynep/zeynep)
- **User Management**: Create new users and view all users
- **File Management**: Upload, view, download, and delete .txt files per user
- **Database Storage**: MySQL backend with user, file, and prediction tables
- **Story Classification**: ML model integration for story classification
- **Model Selection**: Choose between traditional ML and Transformer (CONVBERT) models
- **Prediction History**: View prediction history for each file

## Setup

### 1. Install MySQL Server

**macOS:**
```bash
brew install mysql
brew services start mysql
```

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install mysql-server
sudo systemctl start mysql
```

### 2. Create Database

Run the startup script to create the database and tables:

```bash
python startup.py
```

Or manually:
```bash
mysql -u root -p
CREATE DATABASE StoryStem;
```

### 3. Install Python Dependencies

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 4. Configure Database (if needed)

Edit `startup.py` and `database.py` if your MySQL has a password:
```python
password='your_password'  # Change empty string to your password
```

## Quick Start

```bash
# Run the startup script (recommended)
python startup.py

# Run the Streamlit app
streamlit run app.py
```

## Usage

1. **Login**: Use default credentials (zeynep/zeynep) or create new users
2. **Homepage**: View all users and create new ones
3. **User Pages**: Click on a user to view their files and upload new ones
4. **File Management**: Upload .txt files, view content, or delete them
5. **Predictions**: 
   - Click "Tahmin Yap" (Predict) on any file
   - Select story type (Spilled Juice, Scary Figure, Hurt Knee, Departure, Reunion)
   - Choose model type (Best, Transformer, or ML)
   - View prediction results and history

## Database Schema

- **users**: id, username, password, created_at
- **files**: id, user_id, filename, file_path, file_size, uploaded_at
- **predictions**: id, file_id, story_type, prediction, confidence, model_type, created_at

## File Storage

Files are stored in `data/<user-id>/filename` directory structure.

## Model Information

The application uses pre-trained models stored in `best_models/`:
- Traditional ML models: `best_models/{story}/`
- Transformer models (CONVBERT): `best_models/{story}_CONVBERT_pickle/`

## Troubleshooting

- **MySQL Connection Error**: Make sure MySQL is running and check password in `database.py`
- **Model Loading Error**: Ensure model files exist in `best_models/` directory
- **NLTK Error**: The app will automatically download required NLTK data

