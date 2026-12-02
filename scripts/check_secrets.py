"""Fail CI on high-confidence credential formats in source, without printing values."""
from pathlib import Path
import os
from urllib.parse import urlsplit
from detect_secrets.core.scan import scan_file
from detect_secrets.settings import transient_settings

root=Path(__file__).resolve().parents[1]
skip={'node_modules','.next','.pnpm-store','.git','__pycache__','.pytest_cache','test-results','playwright-report','research-private','.venv'}
plugins=['PrivateKeyDetector','JwtTokenDetector','GitHubTokenDetector','AWSKeyDetector','BasicAuthDetector','AzureStorageKeyDetector','ArtifactoryDetector']
findings=[]
with transient_settings({'plugins_used':[{'name':name} for name in plugins]}):
    paths=[]
    for directory,children,files in os.walk(root):
        children[:]=[name for name in children if name not in skip and not name.startswith('.next')]
        paths.extend(Path(directory)/name for name in files)
    for path in paths:
        if not path.is_file() or any(part in skip for part in path.relative_to(root).parts) or path.suffix in ('.png','.zip','.pyc'):continue
        if path.name in ('.env','.env.local'): continue # Runtime files must be ignored by Git, never packaged.
        for finding in scan_file(str(path)):
            # Explicitly public loopback/CI credentials shipped in the original dev template.
            # No hostname wildcard and no suppression of production or provider credentials.
            if finding.type=='Basic Auth Credentials':
                value=finding.secret_value.strip("'\"")
                line=path.read_text(encoding='utf-8').splitlines()[finding.line_number-1]
                if value in ('localdev','testing') and f'projectxrs:{value}@localhost' in line:
                    continue
                if path.relative_to(root).as_posix()=='.env.example' and value=='localdev' and 'projectxrs:localdev@db:5432/projectxrs' in line:
                    continue
                parsed=urlsplit(value if '://' in value else 'postgresql://'+value)
                if parsed.hostname=='localhost' and parsed.username=='projectxrs' and parsed.password in ('localdev','testing') and parsed.path in ('','/projectxrs'):
                    continue
            findings.append((str(path.relative_to(root)),finding.line_number,finding.type))
for file,line,kind in findings: print(f'{file}:{line}: {kind}; value redacted')
raise SystemExit(1 if findings else 0)
