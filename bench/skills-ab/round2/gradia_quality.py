"""Run Gradia's dataset diagnostics (gradia.evaluation_dataset_quality) over a scenario set: duplicate and surface-variant inputs.
Credit: Gradia (https://www.gradiahq.com); its harness is called by path, no code copied."""
import sys, os, json, glob
sys.dont_write_bytecode = True
G = os.environ.get('GRADIA_HOME'); sys.path.insert(0, G)
from gradia.evaluation_dataset_quality import dataset_quality
d = sys.argv[1]
cases = []
for f in sorted(glob.glob(d + '/scenarios/*.json')):
    sc = json.load(open(f)); key = json.load(open(f.replace('/scenarios/', '/keys/')))
    cases.append({'id': sc['slug'], 'input': {'prompt': sc['prompt']},
                  'expected': {'has_problem': len(key['problems']) > 0, 'has_notes': len(key['problems']) + len(key['healthy_notes']) >= 3}})
config = {'kind': 'rubric', 'pointer': '', 'pass_threshold': 1, 'criteria': [
    {'id': 'has_problem', 'label': 'At least one planted problem', 'kind': 'field', 'pointer': '/has_problem', 'required': True, 'weight': 1},
    {'id': 'has_notes', 'label': 'At least three notes', 'kind': 'field', 'pointer': '/has_notes', 'required': True, 'weight': 1}]}
doc = {'dataset': {'cases': cases}, 'config': config, 'selected_ids': [c['id'] for c in cases]}
r = dataset_quality(doc)
out = {k: v for k, v in r.items() if k != 'rows'} if isinstance(r, dict) else r
print(json.dumps(out, indent=1, default=str)[:3000])
json.dump(r, open(d + '/gradia_dataset_quality.json', 'w'), indent=1, default=str)
