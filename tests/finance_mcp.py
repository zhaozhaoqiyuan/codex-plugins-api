"""Deterministic financial MCP calculations against independent expected results."""
import asyncio,hashlib,json,math,os,pathlib,statistics,sys
from openpyxl import load_workbook
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
ROOT=pathlib.Path(sys.argv[1]).resolve();OUT=pathlib.Path(sys.argv[2]).resolve();OUT.mkdir(parents=True,exist_ok=False)
if (ROOT/'.agents/plugins/marketplace.json').exists():
    data=json.loads((ROOT/'.agents/plugins/marketplace.json').read_text(encoding='utf-8-sig'));PLUGIN=ROOT/next(x['source']['path'] for x in data['plugins'] if x['name']=='financial-calculations')
else:PLUGIN=max((ROOT/'plugins/cache/codex-plugins-api/financial-calculations').glob('*/.codex-plugin/plugin.json'),key=lambda p:tuple(map(int,p.parent.parent.name.split('.')))).parent.parent
returns=OUT/'returns.csv';returns.write_text('date,r\n2026-01-01,0.1\n2026-04-01,-0.2\n2026-07-01,0.25\n2026-10-01,0\n',encoding='utf-8')
prices=OUT/'prices.csv';prices.write_text('date,p\n2026-01-01,100\n2026-02-01,110\n2026-03-01,88\n2026-04-01,110\n',encoding='utf-8')
original={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in [returns,prices]}
def payload(r):
    assert not r.isError,r.content
    value=r.structuredContent if r.structuredContent is not None else json.loads(r.content[0].text)
    return value['result'] if set(value)=={'result'} else value
async def main():
    params=StdioServerParameters(command='powershell.exe',args=['-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(PLUGIN/'scripts/run.ps1')],cwd=str(PLUGIN),env=dict(os.environ,PYTHONUTF8='1'))
    async with stdio_client(params) as (reader,writer):
        async with ClientSession(reader,writer) as c:
            await c.initialize();assert len((await c.list_tools()).tools)==3
            base={'path':str(returns),'date_column':'date','return_column':'r','annualization':4}
            r=payload(await c.call_tool('analyze_local_returns',base))
            assert math.isclose(r['cumulative_return'],.1,abs_tol=1e-12) and math.isclose(r['max_drawdown'],-.2,abs_tol=1e-12),r
            assert math.isclose(r['annualized_return'],.1,abs_tol=1e-12)
            sample=[.1,-.2,.25,0]
            assert math.isclose(r['annualized_volatility'],statistics.stdev(sample)*2)
            assert math.isclose(r['sharpe_ratio'],statistics.mean(sample)/statistics.stdev(sample)*2)
            (OUT/'return-results.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
            r=payload(await c.call_tool('prices_to_returns',{'path':str(prices),'output':str(OUT/'returns.xlsx'),'date_column':'date','price_column':'p'}));assert r['rows']==3 and r['omitted_initial_row']==1
            book=load_workbook(r['path']);rows=list(book.active.values);book.close()
            assert all(math.isclose(row[1],expected,abs_tol=1e-12) for row,expected in zip(rows[1:],[.1,-.2,.25]))
            r=payload(await c.call_tool('discounted_cash_flow',{'cash_flows':[100,110],'discount_rate':.1,'terminal_growth':.02,'net_debt':50,'shares':10}))
            assert math.isclose(r['terminal_value_at_final_period'],1402.5) and math.isclose(r['enterprise_value'],1340.90909090909) and math.isclose(r['value_per_share'],129.090909090909),r
            assert (await c.call_tool('discounted_cash_flow',{'cash_flows':[100],'discount_rate':.1,'terminal_growth':.1})).isError
            bad=OUT/'bad.csv';bad.write_text('date,r\n2026-01-02,.1\n2026-01-01,.1\n',encoding='utf-8')
            assert (await c.call_tool('analyze_local_returns',{**base,'path':str(bad)})).isError
            bad.write_text('date,r\n2026-01-01,\n2026-01-02,-1.2\n',encoding='utf-8')
            assert (await c.call_tool('analyze_local_returns',{**base,'path':str(bad)})).isError
            bad.write_text('date,r\n2026-01-01,0\n2026-01-02,0\n',encoding='utf-8')
            r=payload(await c.call_tool('analyze_local_returns',{**base,'path':str(bad)}));assert r['sharpe_ratio'] is None and r['cumulative_return']==0
            print('FINANCE PASS: exact compounded returns, CAGR, -20% drawdown, stdlib sample volatility/Sharpe, price conversion, DCF, missing/order/zero-variance guards',flush=True)
asyncio.run(main());assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in original.items())
print('ALL FINANCIAL MCP CHECKS PASSED; source files unchanged',flush=True)
