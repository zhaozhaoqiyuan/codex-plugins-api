"""Read-only OOXML diagnostics with the user's MIT MiniMax formula checker."""
import argparse
import json
import posixpath
import zipfile
from xml.etree import ElementTree as ET
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from file_utils import input_path
from vendor import formula_check

server=FastMCP('xlsx-structure',log_level='ERROR')
READ=ToolAnnotations(readOnlyHint=True,destructiveHint=False,openWorldHint=False)
N='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'

def checked(path):
    p=input_path(path,{'.xlsx','.xlsm'})
    with zipfile.ZipFile(p) as z:
        infos=z.infolist();names=[i.filename for i in infos]
        if len(infos)>10000 or sum(i.file_size for i in infos)>100*1024*1024:raise ValueError('Expanded workbook exceeds 100MiB/10000 ZIP entries.')
        if len(set(names))!=len(names):raise ValueError('Duplicate ZIP member names are ambiguous.')
        if any(i.flag_bits&1 or i.filename.startswith('/') or '..' in i.filename.split('/') for i in infos):raise ValueError('Unsupported encrypted/unsafe ZIP members.')
        required={'[Content_Types].xml','xl/workbook.xml','xl/_rels/workbook.xml.rels'}
        if not required.issubset(names):raise ValueError('Required OOXML workbook parts are missing.')
    return p

def structure(p):
    with zipfile.ZipFile(p) as z:
        sheets=formula_check.get_sheet_names(z);files=formula_check.get_sheet_files(z);result=[]
        for rid,name in sheets.items():
            member=files.get(rid)
            # Chart sheets do not have worksheet relationships. Report them explicitly.
            if not member:result.append({'name':name,'type':'non-worksheet','scanned':False});continue
            if member not in z.namelist():raise ValueError('Missing worksheet ZIP member: '+member)
            root=ET.fromstring(z.read(member));cells=root.findall('.//'+N+'c');formulas=[c for c in cells if c.find(N+'f') is not None]
            result.append({'name':name,'type':'worksheet','scanned':True,'member':member,'stored_cells':len(cells),'formula_cells':len(formulas),
                           'formula_cells_without_cached_value':sum(c.find(N+'v') is None or c.find(N+'v').text is None for c in formulas),
                           'merged_ranges':[m.get('ref') for m in root.findall('.//'+N+'mergeCell')][:100]})
        external=[]
        for member in z.namelist():
            if member.endswith('.rels'):
                external.extend({'part':member,'target':r.get('Target')} for r in ET.fromstring(z.read(member)) if r.get('TargetMode')=='External')
        return {'path':str(p),'sheets':result,'has_macros':'xl/vbaProject.bin' in z.namelist(),
                'external_relationships':external[:100],'external_relationship_count':len(external),'source_modified':False}

@server.tool(annotations=READ)
def inspect_xlsx_structure(path:str)->dict:
    """Read XLSX/XLSM ZIP structure: sheets, stored cells, formulas/caches, merges, macros, external links.

    No macros, formulas or external links are executed; source bytes remain unchanged. Not a recalculator.
    """
    return structure(checked(path))

@server.tool(annotations=READ)
def audit_xlsx_formulas(path:str,sheet:str|None=None)->dict:
    """Static XLSX/XLSM formula audit using the user's MiniMax MIT checker with Codex compatibility fixes.

    Finds cached Excel errors and candidate invalid sheet/name references; name/reference heuristics can
    have false positives. Also checks missing shared-formula masters. Does NOT evaluate formulas or prove
    workbook correctness. Max 200 returned findings, total count retained; source is never changed.
    """
    p=checked(path);info=structure(p)
    available=[s['name'] for s in info['sheets'] if s['scanned']]
    if sheet is not None and sheet not in available:raise ValueError('Unknown or non-worksheet sheet.')
    result=formula_check.check(str(p),sheet_filter=sheet)
    with zipfile.ZipFile(p) as z:
        sheets=formula_check.get_sheet_names(z);files=formula_check.get_sheet_files(z)
        for rid,name in sheets.items():
            if sheet is not None and name!=sheet or rid not in files:continue
            cells=ET.fromstring(z.read(files[rid])).findall('.//'+N+'c');masters=set();consumers=[]
            for c in cells:
                f=c.find(N+'f')
                if f is None or f.get('t')!='shared':continue
                si=f.get('si')
                if f.text and f.get('ref') and si is not None:masters.add(si)
                else:consumers.append((c.get('r'),si))
            for cell,si in consumers:
                if si not in masters:result['errors'].append({'type':'missing_shared_formula_master','sheet':name,'cell':cell,'shared_id':si})
    findings=result['errors']
    return {'path':str(p),'sheets_checked':result['sheets_checked'],'primary_formula_count':result['formula_count'],
            'finding_count':len(findings),'findings':findings[:200],'truncated':len(findings)>200,'source_modified':False,
            'scope':'Static only; named-range and sheet-reference candidates require review. No formula execution, recalculation, full syntax/type checking or correctness certification.',
            'formula_cells_without_cached_value':sum(s.get('formula_cells_without_cached_value',0) for s in info['sheets'] if sheet is None or s['name']==sheet)}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');parser.add_argument('--stdio',action='store_true');args=parser.parse_args()
    if args.check:print(json.dumps({'ok':True,'plugin':'xlsx-structure','mode':'static-read-only'}))
    else:server.run(transport='stdio')
