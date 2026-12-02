from rest_framework import serializers

from adsb_pq.sigs import SCHEMES
from adsb_pq.sim import MODES

MAX_TRIALS = 100  # hard cap: runs are synchronous


class RunRequestSerializer(serializers.Serializer):
    scheme = serializers.ChoiceField(choices=sorted(SCHEMES), default="mldsa44")
    mode = serializers.ChoiceField(choices=list(MODES), default="repetition")
    n_aircraft = serializers.IntegerField(min_value=0, max_value=2000, default=200)
    base_loss = serializers.FloatField(min_value=0.0, max_value=0.9, default=0.1)
    burst_len = serializers.FloatField(min_value=0.0, max_value=50.0, default=0.0)
    budget_fraction = serializers.FloatField(min_value=0.005, max_value=1.0, default=0.1)
    redundancy = serializers.FloatField(min_value=0.0, max_value=2.0, default=0.25)
    merkle_leaves = serializers.IntegerField(min_value=1, max_value=1024, default=1)
    trials = serializers.IntegerField(min_value=1, max_value=MAX_TRIALS, default=50)
    deadline_s = serializers.FloatField(min_value=1.0, max_value=86400.0, default=600.0)
    seed = serializers.IntegerField(min_value=0, max_value=2**31 - 1, default=1)
