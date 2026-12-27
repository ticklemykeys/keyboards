"""Dedicated prospective non-destructive R03 BOP service.

Reuses exact reviewed material_v2 material classification, measurement and
report validation; changes only operation setup and auditable ND checks.
No import of CAD at metadata/test module load; no global patch or fallback.
"""
from math import isfinite

def need(ok,msg):
    if not ok:raise ValueError(msg)

def report_checked(algo,gravity,validate,row,save=lambda:None):
    """Perform one native operation with verified non-destructive mode."""
    row.update(completed=False,status_api='BOPAlgo_BOP.Perform + NonDestructive + HasErrors/HasWarnings/GetReport; IsDone if exposed',parallel=False)
    need(callable(getattr(algo,'SetNonDestructive',None))and callable(getattr(algo,'NonDestructive',None)),'native ND setter/getter unavailable')
    algo.SetNonDestructive(True)
    row['non_destructive_before']=algo.NonDestructive()
    need(row['non_destructive_before']is True,'native ND not enabled before Perform')
    row['native_default_fuzzy']=algo.FuzzyValue()
    need(type(row['native_default_fuzzy']) in (int,float) and isfinite(row['native_default_fuzzy'])and row['native_default_fuzzy']>=0,'invalid native fuzzy value')
    save()
    algo.Perform()
    row['completed']=True
    row['non_destructive_after']=algo.NonDestructive()
    row['native_final_fuzzy']=algo.FuzzyValue()
    need(row['non_destructive_after']is True,'native ND changed during Perform')
    need(type(row['native_final_fuzzy']) in (int,float) and isfinite(row['native_final_fuzzy'])and row['native_final_fuzzy']==row['native_default_fuzzy'],'native fuzzy changed/nonfinite')
    row['is_done']=algo.IsDone()if callable(getattr(algo,'IsDone',None))else None
    if callable(getattr(algo,'IsDone',None)):need(row['is_done']is True,'native IsDone false')
    row['has_errors']=algo.HasErrors();row['has_warnings']=algo.HasWarnings()
    need(type(row['has_errors'])is bool and type(row['has_warnings'])is bool,'native report status type')
    report=algo.GetReport()
    need(report is not None,'native report missing')
    for key,level in [('warning_count',gravity.Message_Warning),('alarms',gravity.Message_Alarm),('failures',gravity.Message_Fail)]:
        value=report.GetAlerts(level).Extent()
        need(type(value)is int and value>=0,'invalid native report count')
        row[key]=value
    save()
    validate(row)
    native=algo.Shape()
    row['null_result']=native.IsNull()
    need(row['null_result']is False,'native Boolean null result')
    return native
