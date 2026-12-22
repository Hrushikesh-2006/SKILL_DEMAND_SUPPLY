"""Print usable Gemini model IDs for the locally configured key without revealing it."""
import json, os, urllib.error, urllib.request
from main import load_local_env
load_local_env()
key=os.getenv('GEMINI_API_KEY')
if not key:
    print('GEMINI_API_KEY is not configured')
else:
    req=urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models?key='+key)
    try:
        with urllib.request.urlopen(req,timeout=20) as response:
            data=json.loads(response.read().decode())
        names=[m.get('name') for m in data.get('models',[]) if 'generateContent' in m.get('supportedGenerationMethods',[])]
        print(json.dumps({'status':'ok','models':names},indent=2))
    except urllib.error.HTTPError as exc:
        try: detail=json.loads(exc.read().decode()).get('error',{}).get('message','')
        except (ValueError,AttributeError): detail=''
        print(json.dumps({'status':f'http_{exc.code}','message':detail}))
