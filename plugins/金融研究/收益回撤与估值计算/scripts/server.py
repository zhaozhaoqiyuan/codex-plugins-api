"""Codex financial calculations on explicit local inputs; no quotes or trading connections."""
import argparse,json,math
from datetime import date
import numpy as np
import pandas as pd
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from tabular import read_dataset,require_columns,number,export_frame
from vendor import empyrical_subset as metrics

server=FastMCP('financial-calculations',log_level='ERROR')
READ=ToolAnnotations(readOnlyHint=True,destructiveHint=False,openWorldHint=False)
WRITE=ToolAnnotations(readOnlyHint=False,destructiveHint=False,openWorldHint=False)

def sequence(path,date_column,value_column,sheet,encoding,delimiter):
    headers,rows,warnings=read_dataset(path,sheet,encoding,delimiter);require_columns(headers,[date_column,value_column])
    dates=[];values=[]
    for row in rows:
        text=str(row[date_column])
        try:d=date.fromisoformat(text)
        except (ValueError,TypeError):raise ValueError('Dates must be YYYY-MM-DD; no missing observations are silently removed.')
        if d.isoformat()!=text or dates and text<=dates[-1]:raise ValueError('Dates must be unique, strictly ascending YYYY-MM-DD.')
        value=number(row[value_column])
        if value is None:raise ValueError('All values must be finite numeric observations. Missing/ID text is rejected.')
        dates.append(text);values.append(value)
    if len(values)<2:raise ValueError('At least two complete observations required.')
    return dates,np.asarray(values,dtype=float),warnings

@server.tool(annotations=READ)
def analyze_local_returns(path:str,date_column:str,return_column:str,annualization:int,
                           unit:str='decimal',risk_free_per_period:float=0,sheet:str|None=None,
                           encoding:str='utf-8-sig',delimiter:str=',')->dict:
    """Historical cumulative return, CAGR, sample annual volatility, max drawdown and Sharpe.

    Input dated, equally spaced SIMPLE returns, explicitly unit=decimal (1%=0.01) or percent (1%=1).
    Dates strictly increasing YYYY-MM-DD. No missing values dropped/fill-forward. annualization=periods/year,
    explicitly supplied (e.g. 252 equity trading days, 365 daily 24/7 series, 12 monthly). Risk-free is decimal
    PER PERIOD, even when unit=percent. No data download, cost assumption, forecasts or trade execution.
    """
    if unit not in {'decimal','percent'} or not 1<=annualization<=10000 or not math.isfinite(risk_free_per_period):raise ValueError('Check unit, annualization=1..10000 and finite per-period risk-free return.')
    dates,returns,warnings=sequence(path,date_column,return_column,sheet,encoding,delimiter)
    if unit=='percent':returns=returns/100
    if np.any(returns < -1):raise ValueError('Simple returns cannot be below -100%. Check units or leveraged NAV interpretation.')
    with np.errstate(all='ignore'):
        raw={'cumulative_return':metrics.cum_returns_final(returns),'annualized_return':metrics.annual_return(returns,annualization=annualization),
             'annualized_volatility':metrics.annual_volatility(returns,annualization=annualization),
             'max_drawdown':metrics.max_drawdown(returns),'sharpe_ratio':metrics.sharpe_ratio(returns,risk_free=risk_free_per_period,annualization=annualization)}
    result={k:float(v) if math.isfinite(float(v)) else None for k,v in raw.items()}
    undefined=[k for k,v in result.items() if v is None]
    if undefined:warnings.append('Undefined/overflow metrics returned as null: '+', '.join(undefined))
    warnings.append('Annualization assumes equally spaced periods at the supplied frequency; date gaps/calendar are not inferred. Short histories can make annualized estimates unstable. Costs/cash flows only reflected if already included in returns.')
    result.update(n=len(returns),start_date=dates[0],end_date=dates[-1],annualization=annualization,unit='decimal',risk_free_per_period=risk_free_per_period,warnings=warnings)
    return result

@server.tool(annotations=WRITE)
def prices_to_returns(path:str,output:str,date_column:str,price_column:str,sheet:str|None=None,
                       encoding:str='utf-8-sig',delimiter:str=',')->dict:
    """Convert strictly dated positive prices to simple returns in a NEW XLSX; first row has no return and is omitted.

    No price adjustment or corporate-action/dividend feed. Returns are total returns ONLY if input prices
    correctly reflect those effects. Equal frequency must be checked by user; original file unchanged.
    """
    dates,prices,warnings=sequence(path,date_column,price_column,sheet,encoding,delimiter)
    if np.any(prices<=0):raise ValueError('Prices must be strictly positive.')
    with np.errstate(all='ignore'):returns=prices[1:]/prices[:-1]-1
    if not np.all(np.isfinite(returns)):raise ValueError('Price conversion overflowed.')
    result=export_frame(pd.DataFrame({'date':dates[1:],'simple_return':returns}),output)
    warnings.append('No split/dividend adjustment, currency conversion or gap filling performed; verify input price conventions and equal spacing.')
    result.update(input_prices=len(prices),omitted_initial_row=1,warnings=warnings);return result

@server.tool(annotations=READ)
def discounted_cash_flow(cash_flows:list[float],discount_rate:float,terminal_growth:float,
                          net_debt:float=0,shares:float=1)->dict:
    """Explicit-scenario FCFF DCF: equally spaced END-OF-PERIOD cash flows, constant r and Gordon terminal g.

    Requires r>g, r>-1, g>-1. enterprise=sum(CF_t/(1+r)^t)+CF_N*(1+g)/(r-g)/(1+r)^N;
    equity=enterprise-net_debt; per_share=equity/shares. Keep currency/units consistent. No fetched inputs.
    """
    params=[*cash_flows,discount_rate,terminal_growth,net_debt,shares]
    if not 1<=len(cash_flows)<=1000 or not all(math.isfinite(v) for v in params) or not -.99<discount_rate<=10 or not -.99<terminal_growth<discount_rate or shares<=0:
        raise ValueError('Use 1..1000 finite cash flows, -.99<g<r<=10, r>-.99, and positive finite shares.')
    try:
        pv=math.fsum(cf/(1+discount_rate)**t for t,cf in enumerate(cash_flows,1))
        terminal=cash_flows[-1]*(1+terminal_growth)/(discount_rate-terminal_growth)
        terminal_pv=terminal/(1+discount_rate)**len(cash_flows);enterprise=pv+terminal_pv;equity=enterprise-net_debt;per_share=equity/shares
    except (OverflowError,ZeroDivisionError):raise ValueError('Scenario exceeds supported floating-point range.')
    if not all(math.isfinite(v) for v in [pv,terminal,terminal_pv,enterprise,equity,per_share]):raise ValueError('Scenario overflows numeric calculation.')
    return {'periods':len(cash_flows),'cash_flow_present_value':pv,'terminal_value_at_final_period':terminal,
            'terminal_present_value':terminal_pv,'enterprise_value':enterprise,'net_debt':net_debt,'equity_value':equity,'shares':shares,'value_per_share':per_share,
            'terminal_fraction_of_enterprise':terminal_pv/enterprise if enterprise else None,
            'assumptions':'Scenario only; equally spaced end-period FCFF, constant discount rate and perpetual growth, no automatic input estimates or investment recommendation.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--stdio',action='store_true');a=p.parse_args()
    if a.check:print(json.dumps({'ok':True,'plugin':'financial-calculations','source':'empyrical-0.5.5-selected-functions'}))
    else:server.run(transport='stdio')
