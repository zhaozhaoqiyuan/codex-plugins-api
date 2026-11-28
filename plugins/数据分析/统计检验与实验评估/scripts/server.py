"""Local sample statistics, explicit exclusion counts and deterministic SciPy tests."""
import argparse
import json
import math
import numpy as np
import scipy
from scipy import stats
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from tabular import read_dataset, numeric_column

server=FastMCP('statistics-workbench',log_level='ERROR')
READ=ToolAnnotations(readOnlyHint=True,destructiveHint=False,openWorldHint=False)

def alpha_check(confidence):
    if not 0.5<confidence<1:raise ValueError('confidence must be between 0.5 and 1, exclusively.')
def finite(v):return float(v) if math.isfinite(float(v)) else None
def column(path,column,sheet,encoding,delimiter):
    headers,rows,warnings=read_dataset(path,sheet,encoding,delimiter)
    values,counts=numeric_column(headers,rows,column)
    return values,counts,warnings

@server.tool(annotations=READ)
def mean_confidence_interval(path:str,column_name:str,confidence:float=0.95,sheet:str|None=None,
                             encoding:str='utf-8-sig',delimiter:str=',')->dict:
    """Sample mean, sample SD, quantiles and two-sided Student-t confidence interval from XLSX/CSV.

    Missing/nonnumeric values excluded with counts. Leading-zero IDs are nonnumeric. Requires >=2 usable
    observations; CI assumes independent observations and a suitable mean sampling distribution.
    """
    alpha_check(confidence);values,counts,warnings=column(path,column_name,sheet,encoding,delimiter)
    sample=np.array([v for v in values if v is not None],dtype=float)
    if len(sample)<2:raise ValueError('At least two numeric observations required.')
    mean=float(sample.mean());sd=float(sample.std(ddof=1));margin=float(stats.t.ppf((1+confidence)/2,len(sample)-1)*sd/math.sqrt(len(sample)))
    if not all(math.isfinite(v) for v in [mean,sd,margin]):raise ValueError('Values overflow numeric calculation.')
    return {'column':column_name,**counts,'n':len(sample),'mean':mean,'sample_sd':sd,'median':float(np.median(sample)),
            'q1':float(np.quantile(sample,.25)),'q3':float(np.quantile(sample,.75)),'confidence':confidence,
            'ci_low':mean-margin,'ci_high':mean+margin,'method':'Student t interval for sample mean',
            'assumptions':['independent observations','approximately normal mean sampling distribution'], 'warnings':warnings}

@server.tool(annotations=READ)
def compare_numeric_samples(path:str,a_column:str,b_column:str,method:str='welch',confidence:float=0.95,
                            sheet:str|None=None,encoding:str='utf-8-sig',delimiter:str=',')->dict:
    """Two-sided welch|paired t|mannwhitney (asymptotic) comparison of two columns in one table.

    Paired uses rows where BOTH values are numeric; Welch/Mann-Whitney drop missing values independently.
    Report p-value, actual n, mean difference (A minus B) and t CI when defined. No randomization/causality claim.
    """
    alpha_check(confidence)
    if method not in {'welch','paired','mannwhitney'}:raise ValueError('method=welch|paired|mannwhitney')
    av,ac,warnings=column(path,a_column,sheet,encoding,delimiter);bv,bc,_=column(path,b_column,sheet,encoding,delimiter)
    pairs=[(a,b) for a,b in zip(av,bv) if a is not None and b is not None]
    if method=='paired':a,b=([p[i] for p in pairs] for i in (0,1))
    else:a,b=([v for v in vs if v is not None] for vs in (av,bv))
    a=np.asarray(a,dtype=float);b=np.asarray(b,dtype=float)
    if min(len(a),len(b))<2:raise ValueError('Each effective sample needs at least two observations.')
    if method=='paired' and np.std(a-b,ddof=1)==0:raise ValueError('Paired differences have zero variance; t inference undefined.')
    if method=='welch' and np.std(a,ddof=1)==0 and np.std(b,ddof=1)==0:raise ValueError('Both samples have zero variance; t inference undefined.')
    result=stats.ttest_ind(a,b,equal_var=False) if method=='welch' else stats.ttest_rel(a,b) if method=='paired' else stats.mannwhitneyu(a,b,alternative='two-sided',method='asymptotic')
    if not math.isfinite(float(result.pvalue)):raise ValueError('Statistical inference undefined for these samples.')
    output={'method':method,'alternative':'two-sided','a':ac,'b':bc,'n_a':len(a),'n_b':len(b),'complete_pairs':len(pairs),
            'statistic':finite(result.statistic),'p_value':finite(result.pvalue),'mean_a':finite(a.mean()),'mean_b':finite(b.mean()),
            'mean_difference_a_minus_b':finite(a.mean()-b.mean()),'warnings':warnings,
            'interpretation':'p-value is conditional on assumptions; not a probability that a hypothesis is true. Observational differences do not prove causality.'}
    if method!='mannwhitney':
        ci=result.confidence_interval(confidence_level=confidence);output.update(confidence=confidence,ci_low=finite(ci.low),ci_high=finite(ci.high),degrees_of_freedom=finite(result.df))
    else:output['interpretation']+=' Mann-Whitney compares distributions/ranks, not generally means or medians.'
    output['assumptions']=['independent pairs; approximately normal differences'] if method=='paired' else ['independent observations in and between samples','suitable mean sampling distributions'] if method=='welch' else ['independent observations','asymptotic approximation; ties corrected']
    return output

@server.tool(annotations=READ)
def correlate_columns(path:str,x_column:str,y_column:str,method:str='pearson',sheet:str|None=None,
                       encoding:str='utf-8-sig',delimiter:str=',')->dict:
    """Pearson or Spearman two-sided correlation using complete numeric pairs. Reject constant columns.

    At least 3 pairs; report missing/nonnumeric counts. Correlation does not establish causality;
    p-values assume suitable independent samples and are not adjusted for multiple testing.
    """
    if method not in {'pearson','spearman'}:raise ValueError('method=pearson|spearman')
    xv,xc,warnings=column(path,x_column,sheet,encoding,delimiter);yv,yc,_=column(path,y_column,sheet,encoding,delimiter)
    pairs=[(x,y) for x,y in zip(xv,yv) if x is not None and y is not None]
    if len(pairs)<3:raise ValueError('At least three complete numeric pairs required.')
    x,y=np.array(pairs,dtype=float).T
    if np.ptp(x)==0 or np.ptp(y)==0:raise ValueError('Correlation undefined for constant columns.')
    result=stats.pearsonr(x,y) if method=='pearson' else stats.spearmanr(x,y)
    if not math.isfinite(float(result.statistic)) or not math.isfinite(float(result.pvalue)):raise ValueError('Correlation undefined for these values.')
    return {'method':method,'n_pairs':len(pairs),'x':xc,'y':yc,'correlation':finite(result.statistic),'p_value':finite(result.pvalue),
            'multiple_testing_adjusted':False,'warnings':warnings,'interpretation':'Association is not causation; inspect the plot, outliers and sampling design.'}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');parser.add_argument('--stdio',action='store_true');args=parser.parse_args()
    if args.check:print(json.dumps({'ok':True,'plugin':'statistics-workbench','scipy':scipy.__version__}))
    else:server.run(transport='stdio')
