#!/usr/bin/env python3
"""Chiffre des PDF pour le dépôt public (AES-256-GCM, clé dérivée d'une phrase secrète par PBKDF2).
Usage : VAULT_PASS='...' python3 tools/vault.py add fichier.pdf [slug]
        VAULT_PASS='...' python3 tools/vault.py all dossier_de_pdf/
Seule l'appli (qui connaît la phrase) peut relire ces fichiers."""
import os, sys, json, base64, hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
V = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'vault'); ITER = 600000
os.makedirs(V, exist_ok=True)
pw = os.environ['VAULT_PASS'].strip().lower().encode()
mp = os.path.join(V, 'meta.json')
if os.path.exists(mp): meta = json.load(open(mp))
else: meta = {'salt': base64.b64encode(os.urandom(16)).decode(), 'iter': ITER}
key = PBKDF2HMAC(hashes.SHA256(), 32, base64.b64decode(meta['salt']), meta['iter']).derive(pw)
aes = AESGCM(key)
def enc(b): iv = os.urandom(12); return iv + aes.encrypt(iv, b, None)
meta['check'] = base64.b64encode(enc(b'recueil-ok')).decode() if 'check' not in meta else meta['check']
try: aes.decrypt(base64.b64decode(meta['check'])[:12], base64.b64decode(meta['check'])[12:], None)
except Exception: sys.exit('Mauvaise phrase secrète pour ce coffre.')
json.dump(meta, open(mp, 'w'))
ip = os.path.join(V, 'index.json')
idx = json.load(open(ip)) if os.path.exists(ip) else {'files': {}}
def add(path, slug):
    b = open(path, 'rb').read(); h = hashlib.sha1(b).hexdigest()[:10]
    if idx['files'].get(slug, {}).get('h') == h: return False
    open(os.path.join(V, slug + '.bin'), 'wb').write(enc(b)); idx['files'][slug] = {'h': h, 's': len(b)}; return True
if sys.argv[1] == 'add':
    add(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else os.path.basename(sys.argv[2])[:-4])
else:
    for f in sorted(os.listdir(sys.argv[2])):
        if f.endswith('.pdf'): add(os.path.join(sys.argv[2], f), f[:-4])
json.dump(idx, open(ip, 'w'), separators=(',', ':')); print(len(idx['files']), 'fichiers dans le coffre')
