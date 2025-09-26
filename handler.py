import os
import urllib.request
import zipfile
from shutil import rmtree
from time import time

from sphinx.application import Sphinx

__all__ = ('download', 'validity_check', 'content_handler', 'build_docs')

def download(url: str, filename: str):
    def mb(value: int):
        return format(value / 1024 / 1024, '.2f')

    with urllib.request.urlopen(url) as dl_file:
        with open(filename, 'wb') as out_file:
            downloaded = 0
            while True:
                chunk = dl_file.read(8192)
                if not chunk:
                    break
                downloaded += len(chunk)
                out_file.write(chunk)
                print(f"Downloading `{filename}`.. {mb(downloaded)}MB", end='\r')
            print(f"Finished downloading `{filename}` in total: {mb(downloaded)}MB")


def validity_check(target: str):
    if os.path.isfile(target) and time() - os.path.getmtime(target) >= 25200:
        return True

    return not os.path.isfile(target)


def content_handler(url: str = None, filename: str = None):
    url = url or 'https://github.com/kivy/kivy/archive/refs/heads/master.zip'
    os.makedirs('cache', exist_ok=True)
    filename = filename or 'cache/kivy.zip'

    if validity_check(filename):
        _folder = filename.split('.')[0]

        if os.path.isdir(_folder):
            rmtree(_folder)

        if os.path.isfile(filename):
            os.remove(filename)

        download(url, filename)

        with zipfile.ZipFile(filename,'r') as zip_ref:
            zip_ref.extractall(_folder)

        return True


def build_docs(output_directory: str = None):
    script_location = os.path.dirname(os.path.realpath(__file__))
    os.makedirs('cache', exist_ok=True)
    package_location = 'cache/kivy/kivy-master/kivy'
    output_directory = output_directory or 'documentation'
    os.makedirs(output_directory, exist_ok=True)

    app = Sphinx(srcdir=package_location,
                 confdir=script_location,
                 outdir=output_directory,
                 doctreedir=os.path.join(output_directory, '.doctrees'),
                 buildername='text',
                 warningiserror=False,
                 warning=None)

    try:
        # Building the json files
        print("Attempting to build Sphinx documentation")
        os.mknod(os.path.join(script_location, package_location, 'index.py'))
        app.build()
        cached_kivy = os.path.join('cache', 'kivy')
        if os.path.isdir(cached_kivy):
            rmtree(cached_kivy)
    except Exception as e:
        print(f"Error building Sphinx documentation: {e}")
        return


if __name__ == '__main__':
    if content_handler():
        build_docs()
