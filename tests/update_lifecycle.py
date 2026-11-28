"""Exercise real Codex install/update commands in an isolated API-configured home."""
import hashlib, json, os, pathlib, shutil, subprocess, sys, tomllib, uuid
repo=pathlib.Path(sys.argv[1]).resolve()
work=pathlib.Path(sys.argv[2]).resolve()/("update-test-"+uuid.uuid4().hex[:8])
fixture=work/"market";home=work/"codex-home";client=work/"client"
home.mkdir(parents=True)
shutil.copytree(repo/"plugins",fixture/"plugins",ignore=shutil.ignore_patterns("__pycache__","*.pyc","*.png"))
shutil.copytree(repo/".agents",fixture/".agents")
original_config='model = "gpt-5.1"\nmodel_provider = "customer-api"\n\n[model_providers.customer-api]\nname = "customer-api"\nbase_url = "https://customer-api.example.invalid/v1"\nwire_api = "responses"\nenv_key = "CODEX_MARKET_TEST_KEY"\n'
(home/"config.toml").write_text(original_config,encoding="utf-8")
auth=b'{"OPENAI_API_KEY":"test-not-a-real-key"}'
(home/"auth.json").write_bytes(auth)
env=dict(os.environ, CODEX_MARKET_TEST_KEY="test-not-a-real-key")
def run(script,*args,expected=0):
    process=subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-ExecutionPolicy","Bypass","-File",str(script),*map(str,args)],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding="utf-8",errors="replace",timeout=1200)
    (work/("run-"+str(len(list(work.glob("run-*.log"))))+".log")).write_text(process.stdout,encoding="utf-8")
    if process.returncode!=expected: raise AssertionError(process.stdout[-7000:])
    return process.stdout
run(repo/"tools/install.ps1","-NoSchedule","-Source",fixture,"-ClientRoot",client,"-CodexHome",home)
state=json.loads((client/"state.json").read_text(encoding="utf-8-sig"))
expected_count=len(json.loads((fixture/".agents/plugins/marketplace.json").read_text(encoding="utf-8-sig"))["plugins"])
assert len(state["plugins"])==expected_count,state
old=pathlib.Path(state["plugins"]["office-suite"]["installedPath"])
(old/".env").write_text("CUSTOMER_SETTING=keep-me\n",encoding="utf-8")
custom_config=pathlib.Path(env["CODEX_API_PLUGIN_CACHE"])/"config/office-suite.json"
settings=json.loads(custom_config.read_text(encoding="utf-8-sig"))
settings["customerNote"]="保留客户自定义配置"
custom_config.write_text(json.dumps(settings,ensure_ascii=False),encoding="utf-8")
custom_hash=hashlib.sha256(custom_config.read_bytes()).hexdigest()
catalog=json.loads((fixture/".agents/plugins/marketplace.json").read_text(encoding="utf-8-sig"))
office_source=fixture/next(p["source"]["path"] for p in catalog["plugins"] if p["name"]=="office-suite")
manifest_file=office_source/".codex-plugin/plugin.json"
manifest=json.loads(manifest_file.read_text(encoding="utf-8-sig"))
manifest["version"]="1.0.2"
manifest_file.write_text(json.dumps(manifest,ensure_ascii=False),encoding="utf-8")
run(client/"sync.ps1","-Mode","Update","-ClientRoot",client)
state=json.loads((client/"state.json").read_text(encoding="utf-8-sig"))
assert state["plugins"]["office-suite"]["version"]=="1.0.2",state
new=pathlib.Path(state["plugins"]["office-suite"]["installedPath"])
assert (new/".env").read_text(encoding="utf-8-sig")=="CUSTOMER_SETTING=keep-me\n"
assert hashlib.sha256(custom_config.read_bytes()).hexdigest()==custom_hash
print("UPDATE PASS: 1.0.1 -> 1.0.2, external settings and legacy .env preserved",flush=True)
manifest["version"]="1.0.3"
manifest_file.write_text(json.dumps(manifest,ensure_ascii=False),encoding="utf-8")
entry=office_source/"scripts/office_tools.py"
source=entry.read_text(encoding="utf-8-sig")
entry.write_text(source.replace("if args.check:","if args.check:\n        raise RuntimeError('intentional broken release fixture')"),encoding="utf-8")
run(client/"sync.ps1","-Mode","Update","-ClientRoot",client,expected=1)
state=json.loads((client/"state.json").read_text(encoding="utf-8-sig"))
assert state["plugins"]["office-suite"]["version"]=="1.0.2"
assert new.exists() and (new/".env").exists()
assert hashlib.sha256(custom_config.read_bytes()).hexdigest()==custom_hash
print("UPDATE PASS: broken 1.0.3 rejected; working 1.0.2 retained",flush=True)
config_path=home/"config.toml"
text=config_path.read_text(encoding="utf-8-sig")
enabled='[plugins."office-suite@codex-plugins-api"]\nenabled = true'
assert enabled in text,text
config_path.write_text(text.replace(enabled,enabled.replace('true','false')),encoding="utf-8")
output=run(client/"sync.ps1","-Mode","Update","-ClientRoot",client)
assert "office-suite disabled by user; unchanged." in output,output
assert tomllib.loads(config_path.read_text(encoding="utf-8-sig"))["plugins"]["office-suite@codex-plugins-api"]["enabled"] is False
assert new.exists() and hashlib.sha256(custom_config.read_bytes()).hexdigest()==custom_hash
print("UPDATE PASS: user-disabled plugin stays disabled and skips broken candidate",flush=True)
config=tomllib.loads((home/"config.toml").read_text(encoding="utf-8-sig"))
for key,value in tomllib.loads(original_config).items(): assert config[key]==value,(key,config[key])
assert (home/"auth.json").read_bytes()==auth
print("API CONFIG PASS: model/provider/endpoint/auth unchanged",flush=True)
print("ALL UPDATE CHECKS PASSED",str(work),flush=True)
