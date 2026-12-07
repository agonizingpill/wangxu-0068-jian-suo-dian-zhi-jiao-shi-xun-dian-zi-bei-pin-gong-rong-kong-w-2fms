"""Rank compatible spares by Mahalanobis distance on measured hole tolerances."""
import numpy as np

LIMIT=12.0
DIMENSIONS=("mounting_pitch","hole_offset","depth_mm")


def rank(target,available,training):
    x=np.array([[row[key] for key in ("pitch_error","offset_error","depth_error")] for row in training])
    center=x.mean(axis=0)
    covariance=np.cov(x,rowvar=False)+np.eye(3)*.0025
    fitted=[]
    for donor in available:
        deltas=np.array([donor[key]-target[key] for key in DIMENSIONS])
        residual=deltas-center
        squared=float(residual @ np.linalg.solve(covariance,residual))
        loaded=donor["rated_load"]>=target["expected_load"]
        fitted.append({"spare_code":donor["code"],"distance_sq":squared,"geometry_fit":squared<=LIMIT,
                       "supports_load":loaded,"mixed_revision":donor["original_revision"]!=target["revision"],
                       "deltas":deltas.tolist()})
    fitted.sort(key=lambda found:(not (found["geometry_fit"] and found["supports_load"]),found["distance_sq"],found["spare_code"]))
    return fitted,{"matrix":covariance.tolist(),"center":center.tolist(),"limit":LIMIT,"training_count":len(training)}
