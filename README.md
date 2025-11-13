# Gestor de Historias Visuales

Una aplicación Streamlit para gestionar historias visuales desde archivos parquet y subirlas a Supabase.

## Características

- Cargar archivos parquet que contienen historias visuales
- Navegar y previsualizar historias con imágenes y texto
- Subir historias seleccionadas a la base de datos Supabase
- Soporte para metadatos de historias e información de licencias

## Configuración

1. Instalar dependencias:
```bash
pip install -r requirements.txt
```

2. Ejecutar la aplicación:
```bash
streamlit run app.py
```

## Configuración

### Configuración de Supabase
1. Crear un proyecto en Supabase
2. Ejecutar el script SQL en `setup_database.sql` para crear las tablas requeridas
3. Obtener tu URL de Supabase y clave anónima desde la configuración del proyecto
4. Ingresar estas credenciales en la barra lateral de la aplicación

### Formato de Datos
La aplicación espera archivos parquet con la siguiente estructura:
- `title`: Título de la historia
- `license`: Información de licencia (ej., "cc-by-nc")
- `album_id`: Identificador del álbum
- `story`: Diccionario que contiene:
  - `image_id`: Lista de IDs de imágenes
  - `image_url`: Lista de URLs de imágenes
  - `story_index`: Lista de índices de la historia
  - `story_id`: Lista de IDs de la historia
  - `text`: Lista de contenido de texto para cada página

## Uso

1. Configurar las credenciales de Supabase en la barra lateral
2. Cargar un archivo parquet (por defecto: 0000.parquet)
3. Seleccionar una historia de la lista
4. Previsualizar el contenido de la historia con imágenes
5. Elegir un tono y subir a Supabase

## Esquema de Base de Datos

La aplicación sube historias a una base de datos Supabase con la siguiente estructura:
- Las historias se almacenan en la tabla `stories`
- El contenido se almacena como JSONB con formato estructurado
- Las imágenes se almacenan como arrays de URLs
- Los metadatos incluyen información de licencia y álbum