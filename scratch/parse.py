import json
import sys

sys.stdout.reconfigure(encoding='utf-8')
log_file = r'C:\Users\mfgul\.gemini\antigravity\brain\52dd0536-1333-4ea1-b5b0-15dd1a330342\.system_generated\logs\transcript.jsonl'

try:
    with open(log_file, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                data = json.loads(line)
                if data.get('type') == 'USER_INPUT':
                    text = data.get('content', '').split('</USER_REQUEST>')[0].replace('<USER_REQUEST>\n', '').strip()
                    print('---', text)
            except Exception as e:
                pass
except Exception as e:
    print('Error:', e)
