"""Start the Inspector without accidentally reusing an incompatible server."""
import json
import socket
import sys
import urllib.request
import webbrowser
from pathlib import Path

from server import main, SCHEMA_PROTOCOL

def launch():
    port=8765
    url=f'http://127.0.0.1:{port}'
    try:
        with socket.create_connection(('127.0.0.1',port),timeout=1):
            occupied=True
    except OSError:
        occupied=False
    if occupied:
        try:
            with urllib.request.urlopen(url+'/api/health',timeout=2) as r:
                info=json.load(r)
        except Exception:
            info={}
        if info.get('service')=='trueform-inspector' and info.get('protocol')==SCHEMA_PROTOCOL:
            print('Compatible Inspector already running at '+url)
            webbrowser.open(url)
            return 0
        print('Port 8765 is occupied by an older or different service.')
        print('Stop that service, then start the Inspector again. No second server was started.')
        return 1
    sys.argv=[str(Path(__file__).with_name('server.py')),'--open']
    main()
    return 0

if __name__=='__main__':
    raise SystemExit(launch())
