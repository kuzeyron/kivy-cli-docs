project = 'CLI documentation of Kivy'
copyright = '2025 - Kivy'
author = 'kuzeyron'
version = release = '1.0'

exclude_patterns = [
    '_build',
    'Thumbs.db',
    '.DS_Store',
]
extensions = ['sphinx.ext.autodoc']
language = 'en'
master_doc = 'index'
pygments_style = 'sphinx'
source_suffix = {
    '.py': 'restructuredtext'
}
templates_path = ['_templates']

html_theme = 'alabaster'
html_static_path = ['_static']