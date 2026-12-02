import json
import re

from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.response import Response

from adsb_pq.frag import DEFAULT_CONFIG, n_fragments
from adsb_pq.sigs import SCHEMES
from adsb_pq.sim import SimParams, run
from adsb_pq.tesla import Bootstrap

from .models import Run
from .serializers import RunRequestSerializer

_NAME = re.compile(r"^[a-z0-9_]{1,40}$")


@api_view(["GET"])
def health(request):
    return Response({"status": "ok"})


@api_view(["GET"])
def schemes(request):
    out = []
    for s in SCHEMES.values():
        blob = Bootstrap.size() + s.sig_bytes
        out.append({
            "name": s.name, "label": s.label, "family": s.family, "standard": s.standard,
            "pk_bytes": s.pk_bytes, "sig_bytes": s.sig_bytes,
            "raw_msgs_no_header": -(-8 * s.sig_bytes // 56),
            "msgs_with_headers": n_fragments(blob, DEFAULT_CONFIG),
        })
    return Response(out)


@api_view(["GET"])
def results_index(request):
    names = sorted(p.stem for p in settings.RESULTS_DIR.glob("*.json") if p.stem != "schema")
    return Response(names)


@api_view(["GET"])
def results_detail(request, experiment):
    if not _NAME.match(experiment):
        return Response({"detail": "bad experiment name"}, status=400)
    path = settings.RESULTS_DIR / f"{experiment}.json"
    if not path.is_file():
        return Response({"detail": "not found"}, status=404)
    return Response(json.loads(path.read_text(encoding="utf-8")))


@api_view(["GET", "POST"])
def runs(request):
    if request.method == "GET":
        return Response([{"id": r.id, "created_at": r.created_at, "params": r.params}
                         for r in Run.objects.all()[:20]])
    ser = RunRequestSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    params = SimParams(**ser.validated_data, max_passes=60)
    result = run(params)
    rec = Run.objects.create(params=ser.validated_data, result_json=result)
    return Response({"id": rec.id, **result}, status=201)
