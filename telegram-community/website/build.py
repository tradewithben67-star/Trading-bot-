# Setzt Logo und Icon als Base64 in worker.js ein und schreibt das Ergebnis nach argv[1].
import base64, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'worker.js')).read()
b64 = lambda f: base64.b64encode(open(os.path.join(HERE, f), 'rb').read()).decode()
open(sys.argv[1], 'w').write(src.replace('__LOGO__', b64('logo.jpg')).replace('__ICON__', b64('icon.png')))
