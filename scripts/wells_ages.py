"""Compare two calibration curves and conditional marine-carbon scenarios."""
import json
import math
import numpy as np
import atlas_offsets as o


def grids(step):
    curves = o._curves(o.c.CACHE)[0]
    meta=json.loads(o.CURVE_PINS.read_bytes())["files"]
    curves["IntCal13"]=o.g._read_curve("IntCal13",o.c.CACHE/"gades",meta)[0]
    # Compare over the common calendar domain, not a cropped Classical-period window.
    years=np.arange(step/2,50_000,step)
    return years, {name:(np.interp(years,r.calendar_bp,r.means),np.interp(years,r.calendar_bp,r.sigmas))
                   for name,r in curves.items()}


def mix(air,sea,fraction,offset,error,rho=0):
    # Weights are fractions of dated carbon, not fractions of dietary calories.
    if not 0<=fraction<=1 or not -1<=rho<=1 or error<0:
        raise ValueError("Check carbon fraction, covariance and regional error")
    a,b=air
    c,d=sea
    scale=8033.
    t=(1-fraction)*np.exp(-a/scale)
    m=fraction*np.exp(-(c+offset)/scale)
    mean=-scale*np.log(t+m)
    variance=(t*b)**2 + (m*d)**2 + (m*error)**2 + 2*rho*t*b*m*d
    return mean,np.sqrt(variance)/(t+m)


def weights(model,age,sigma):
    centre,spread=model
    var=spread**2+sigma**2
    raw=np.exp(-.5*(age-centre)**2/var)/np.sqrt(var)
    assert np.isfinite(raw).all() and raw.sum()>0
    return raw/raw.sum()


def examine(years,mass):
    step=years[1]-years[0]
    pre=float(mass[years>o._older_than_cutoff(347)].sum()) if step<1 else None
    d=o.c.Distribution(0,step,mass)
    intervals,total=d.hpd(o.c.HPD_LEVEL)
    result=o._tail_masses(d)
    if pre is not None:
        assert abs(pre-result["347_bce"])<1e-10
    return {"pre347":round(result["347_bce"],7),"pre400":round(result["400_bce"],7),
            "hpdBCE":[[round(hi-1949,2),round(lo-1949,2),round(float(d.interval_mass(lo,hi)),5)]
                      for lo,hi in reversed(intervals)],"hpdTotal":round(total,6)}


def run(assays,step):
    codes=["UE39","UE36","Beta-591064","CNA-5022.1.1","Beta-591067","Beta-540789"]
    if assays!=dict(zip(codes,[2150,2100,2280,2330,2320,2280],strict=True)):
        raise ValueError("Check lab codes and carbon ages")
    years,curves=grids(step)
    results,ordered={},{}
    for name in ("IntCal13","IntCal20"):
        w={k:weights(curves[name],a,30) for k,a in assays.items()}
        results[name]={k:examine(years,v) for k,v in w.items()}
        # Equal-time cells receive half weight for the possible ordering within a cell.
        boundary=o._older_than_cutoff(347)
        past=np.clip((years-boundary)/step+.5,0,1)
        p,q=w["UE39"],w["UE36"]
        prior=p*(np.cumsum(q)-q/2)
        ordered[name]={"probabilityOfOrder":round(float(prior.sum()),6),
                       "pre347Conditional":round(float((past@prior)/prior.sum()),7),
                       "pre347ByInheritedYears":{str(k):round(float(p@np.clip((years-boundary-k)/step+.5,0,1)),7)
                                                 for k in (0,25,50,100)}}
    sensitivity=[]
    zones = {s.id:s for s in o.c.SCENARIOS}
    for key in ("andalusian_all","andalusian_low","andalusian_high"):
        s=zones[key]
        assert s.curve=="Marine20"
        for f in (.1,.25,.5):
            for rho in ((0,1) if s.id=="andalusian_all" else (0,)):
                model=mix(curves["IntCal20"],curves["Marine20"],f,s.delta_r,s.sigma_delta_r,rho)
                vals={str(a):round(float(weights(model,a,30)@past),7) for a in (2280,2320,2330)}
                sensitivity.append({"fraction":f,"offset":s.delta_r,"sigma":s.sigma_delta_r,"curveCorrelation":rho,
                                    "pre347ByLabAge":vals})
    return {"air":results,"orderOnly":ordered,"marineStress":sensitivity}
