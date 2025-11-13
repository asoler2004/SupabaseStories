import streamlit as st
import pandas as pd
import json
from supabase import create_client, Client
from datetime import datetime
import ast
import requests
import uuid
import numpy as np
import re
import unicodedata
from typing import Dict, List, Any
from io import BytesIO

# Page configuration
st.set_page_config(
    page_title="Gestor de Historias Visuales",
    page_icon="📚",
    layout="wide"
)

# Initialize session state
if 'selected_story' not in st.session_state:
    st.session_state.selected_story = None
if 'parquet_data' not in st.session_state:
    st.session_state.parquet_data = None

def load_parquet_file(file_path: str) -> pd.DataFrame:
    """Load and process parquet file"""
    try:
        df = pd.read_parquet(file_path)
        return df
    except Exception as e:
        st.error(f"Error cargando archivo parquet: {str(e)}")
        return None

def parse_story_data(story_dict: Dict) -> Dict:
    """Parse story dictionary to extract structured data"""
    if isinstance(story_dict, str):
        story_dict = ast.literal_eval(story_dict)
    
    return {
        'image_id': story_dict.get('image_id', []),
        'image_url': story_dict.get('image_url', []),
        'story_index': story_dict.get('story_index', []),
        'story_id': story_dict.get('story_id', []),
        'text': story_dict.get('text', [])
    }

def is_array_like(obj) -> bool:
    """Check if object is array-like (list, numpy array, etc.)"""
    return hasattr(obj, '__iter__') and not isinstance(obj, (str, dict))

def to_list(obj) -> list:
    """Convert array-like object to Python list"""
    if obj is None:
        return []
    if isinstance(obj, list):
        return obj
    if hasattr(obj, 'tolist'):  # numpy array
        return obj.tolist()
    if is_array_like(obj):
        return list(obj)
    return [obj]  # single item

def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename for safe storage in Supabase
    - Convert to ASCII
    - Remove/replace problematic characters
    - Use only alphanumeric, hyphens, and underscores
    """
    # Convert to ASCII, removing accents and special characters
    filename = unicodedata.normalize('NFKD', filename)
    filename = filename.encode('ascii', 'ignore').decode('ascii')
    
    # Replace spaces with underscores
    filename = filename.replace(' ', '_')
    
    # Remove or replace problematic characters, keep only alphanumeric, hyphens, underscores, and dots
    filename = re.sub(r'[^a-zA-Z0-9._-]', '', filename)
    
    # Remove multiple consecutive underscores/hyphens
    filename = re.sub(r'[_-]+', '_', filename)
    
    # Remove leading/trailing underscores or hyphens
    filename = filename.strip('_-')
    
    # Ensure filename is not empty
    if not filename:
        filename = 'unnamed'
    
    # Limit length to avoid filesystem issues
    if len(filename) > 100:
        filename = filename[:100]
    
    return filename

def create_supabase_client(url: str, key: str) -> Client:
    """Create Supabase client"""
    try:
        return create_client(url, key)
    except Exception as e:
        st.error(f"Error conectando a Supabase: {str(e)}")
        return None

def download_image(url: str) -> bytes:
    """Download image from URL and return bytes"""
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        return response.content
    except Exception as e:
        st.error(f"Error descargando imagen de {url}: {str(e)}")
        return None

def upload_image_to_supabase(supabase: Client, image_url: str, user_id: str, story_title: str, image_index: int) -> str:
    """Upload image to Supabase storage and return the public URL"""
    try:
        # Download image
        image_data = download_image(image_url)
        if not image_data:
            return None
        
        # Get and validate file extension
        file_extension = image_url.split('.')[-1].lower()
        if file_extension not in ['jpg', 'jpeg', 'png', 'gif', 'webp']:
            file_extension = 'jpg'
        
        # Sanitize user_id and story_title for safe filename
        safe_user_id = sanitize_filename(user_id)
        safe_story_title = sanitize_filename(story_title)
        
        # Generate unique, sanitized filename
        unique_id = uuid.uuid4().hex[:8]
        filename = f"{safe_user_id}/{safe_story_title}_{image_index}_{unique_id}.{file_extension}"
        
        # Double-check filename is safe (should be redundant but ensures safety)
        filename = sanitize_filename(filename.replace('/', '__SLASH__')).replace('__SLASH__', '/')
        
        # Upload to storage
        result = supabase.storage.from_("story-images").upload(filename, image_data)
        
        if result:
            # Get public URL
            public_url = supabase.storage.from_("story-images").get_public_url(filename)
            return public_url
        else:
            st.error(f"Error subiendo imagen {image_index}")
            return None
            
    except Exception as e:
        st.error(f"Error procesando imagen {image_index}: {str(e)}")
        return None

def format_story_content(story_data: Dict, title: str, uploaded_image_urls: List[str] = None) -> Dict:
    """Format story data for Supabase upload"""
    texts = to_list(story_data['text'])
    
    # Create structured content - store all texts in body array as requested
    content = {
        "title": title,
        "hook": texts[0] if len(texts) > 0 else "",
        "body": texts,  # Store all story texts in body array
        "call_to_action": texts[-1] if len(texts) > 1 else "",
        "full_text": " ".join(str(text) for text in texts) if texts else ""
    }
    
    return content

def upload_to_supabase(supabase: Client, story_row: pd.Series, user_id: str, tone: str, use_service_key: bool = False) -> bool:
    """Upload story to Supabase database with images uploaded to storage"""
    try:
        story_data = parse_story_data(story_row['story'])
        # print(story_data)
        
        # Get original image URLs - convert arrays to lists
        original_image_urls = to_list(story_data['image_url'])
        story_ids = to_list(story_data['story_id'])
        
        # Upload images to Supabase storage
        st.info("📤 Subiendo imágenes al almacenamiento de Supabase...")
        uploaded_image_urls = []
        
        progress_bar = st.progress(0)
        total_images = len(original_image_urls)
        
        for i, img_url in enumerate(original_image_urls):
            progress_bar.progress((i + 1) / total_images)
            st.info(f"Subiendo imagen {i + 1} de {total_images}...")
            
            uploaded_url = upload_image_to_supabase(supabase, img_url, user_id, story_row['title'], i)
            if uploaded_url:
                uploaded_image_urls.append(uploaded_url)
            else:
                # If upload fails, keep original URL as fallback
                uploaded_image_urls.append(img_url)
                st.warning(f"No se pudo subir la imagen {i + 1}, usando URL original")
        
        progress_bar.empty()
        st.success(f"✅ {len(uploaded_image_urls)} imágenes procesadas")
        
        # Format content with uploaded image URLs
        content = format_story_content(story_data, story_row['title'], uploaded_image_urls)
        
        # Prepare data for insertion
        story_record = {
            'user_id': str(user_id),
            'title': str(story_row['title']),
            'content': content,
            'tone': str(tone),
            'images': uploaded_image_urls,  # Store Supabase URLs in images array
            'status': 'published',
            'metadata': {
                'license': str(story_row['license']),
                'album_id': str(story_row['album_id']),
                'original_story_id': story_ids[0] if len(story_ids) > 0 else None,
                'original_image_urls': original_image_urls  # Keep reference to original URLs
            }
        }
        
        # Insert into database
        st.info("💾 Guardando historia en la base de datos...")
        result = supabase.table('stories').insert(story_record).execute()
        
        # Check result more safely
        if result and hasattr(result, 'data') and result.data is not None and len(result.data) > 0:
            st.success(f"🎉 Historia '{story_row['title']}' subida exitosamente!")
            st.success(f"📊 Contenido: {len(story_data['text'])} páginas de texto")
            st.success(f"🖼️ Imágenes: {len(uploaded_image_urls)} imágenes almacenadas")
            return True
        else:
            st.error("Error al subir la historia - no se recibieron datos")
            return False
            
    except Exception as e:
        error_msg = str(e)
        if "row-level security policy" in error_msg:
            st.error("❌ Error de política RLS: El usuario no tiene permisos para insertar datos")
            st.info("💡 Soluciones posibles:")
            st.info("1. Usa una clave de servicio en lugar de clave anónima")
            st.info("2. Modifica las políticas RLS en Supabase para permitir inserciones públicas")
            st.info("3. Implementa autenticación de usuario en la aplicación")
        else:
            st.error(f"Error subiendo a Supabase: {error_msg}")
            st.error(f"Detalles del error: {type(e).__name__}")
        return False

# Main app
def main():
    st.title("📚 Gestor de Historias Visuales")
    st.markdown("Carga archivos parquet, navega historias visuales y súbelas a la base de datos Supabase")
    
    # Sidebar for configuration
    with st.sidebar:
        st.header("Configuración")
        
        # Supabase configuration
        st.subheader("Configuración de Supabase")
        supabase_url = st.text_input("URL de Supabase", type="password")
        
        # Key type selection
        key_type = st.radio(
            "Tipo de clave:",
            ["Clave Anónima", "Clave de Servicio"],
            help="La clave de servicio evita las políticas RLS y permite insertar datos directamente"
        )
        
        if key_type == "Clave Anónima":
            supabase_key = st.text_input("Clave Anónima de Supabase", type="password")
            st.warning("⚠️ Si usas clave anónima, asegúrate de que las políticas RLS permitan inserciones sin autenticación")
        else:
            supabase_key = st.text_input("Clave de Servicio de Supabase", type="password")
            st.info("ℹ️ La clave de servicio evita las restricciones RLS")
        
        user_id = st.text_input("ID de Usuario", value="demo_user")
        
        # File upload
        st.subheader("Fuente de Datos")
        use_default = st.checkbox("Usar archivo por defecto 0000.parquet", value=True)
        
        if not use_default:
            uploaded_file = st.file_uploader("Subir Archivo Parquet", type=['parquet'])
        else:
            uploaded_file = None
    
    # Load data
    if use_default:
        df = load_parquet_file("0000.parquet")
    elif uploaded_file:
        df = pd.read_parquet(uploaded_file)
    else:
        df = None
        
    if df is not None:
        st.session_state.parquet_data = df
        
        # Story selector dropdown
        st.header("Seleccionar una Historia")
        story_options = ["Selecciona una historia..."] + [f"{idx}: {row['title']}" for idx, row in df.iterrows()]
        selected_option = st.selectbox("Elige una historia para ver:", story_options)
        
        if selected_option != "Selecciona una historia...":
            # Extract the index from the selected option
            selected_idx = int(selected_option.split(":")[0])
            st.session_state.selected_story = df.iloc[selected_idx]
        
        st.write(f"Se encontraron {len(df)} historias en total")
        
    else:
        st.info("Por favor carga un archivo parquet para ver las historias")
    
    # Story display area
    if st.session_state.selected_story is not None:
        story = st.session_state.selected_story
        
        st.divider()
        st.header("Detalles de la Historia")
        
        # Story header
        st.subheader(story['title'])
        st.caption(f"Licencia: {story['license']} | ID del Álbum: {story['album_id']}")
        
        # Parse and display story content
        try:
            story_data = parse_story_data(story['story'])
            
            # Display story with images - convert arrays to lists
            texts = to_list(story_data['text'])
            images = to_list(story_data['image_url'])
            
            for i, (text, img_url) in enumerate(zip(texts, images)):
                st.markdown(f"**Página {i+1}:**")
                
                # Create two columns for image and text
                img_col, text_col = st.columns([1, 2])
                
                with img_col:
                    try:
                        st.image(img_url, caption=f"Imagen {i+1}", width='stretch')
                    except:
                        st.error(f"No se pudo cargar la imagen {i+1}")
                
                with text_col:
                    st.write(text)
                
                st.divider()
            
            # Upload section
            st.subheader("Subir a Supabase")
            
            if supabase_url and supabase_key:
                col1, col2 = st.columns([1, 1])
                
                with col1:
                    tone_options = ['inspiracional', 'educativo', 'entretenido', 'informativo', 'emocional']
                    selected_tone = st.selectbox("Selecciona el tono de la historia:", tone_options)
                
                with col2:
                    st.write("")  # Empty space for alignment
                    if st.button("🚀 Subir Historia", type="primary"):
                        supabase = create_supabase_client(supabase_url, supabase_key)
                        if supabase:
                            use_service_key = (key_type == "Clave de Servicio")
                            upload_to_supabase(supabase, story, user_id, selected_tone, use_service_key)
            else:
                st.warning("Por favor configura las credenciales de Supabase en la barra lateral")
                
        except Exception as e:
            st.error(f"Error procesando datos de la historia: {str(e)}")
            st.json(story['story'])
    else:
        if df is not None:
            st.info("👆 Selecciona una historia del menú desplegable de arriba para ver sus detalles")

if __name__ == "__main__":
    main()