"""Cria o .env uma única vez. Uso: python criar_env.py amzn1.ask.skill.xxxx [endereco.do.site,outro]"""

import os
import re
import secrets
import sys

pasta = os.path.dirname(os.path.abspath(__file__))
caminho = os.path.join(pasta, '.env')
hosts = sys.argv[2] if len(sys.argv) == 3 else 'nazaap.com,www.nazaap.com'
if (len(sys.argv) not in (2, 3) or not re.match(r'^amzn1\.ask\.skill\.[\w-]+$', sys.argv[1])
        or not re.match(r'^[a-z0-9.,-]+$', hosts)):
    sys.exit('Uso: python criar_env.py amzn1.ask.skill.xxxx [endereco.do.site]')
if os.path.exists(caminho):
    sys.exit('O .env já existe e não foi alterado.')
token = secrets.token_hex(32)
with os.fdopen(os.open(caminho, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as f:
    f.write('DOMUS_SECRET_KEY=%s\nDOMUS_SKILL_ID=%s\nDOMUS_RELAY_TOKEN=%s\n'
            'DOMUS_HOSTS=%s\n' % (secrets.token_hex(32), sys.argv[1], token, hosts))
print('Criado. No computador de casa, acrescente em studio/.env:\n\nRELAY_TOKEN=%s\n\n'
      'É uma senha: não envie por chat ou e-mail.' % token)
