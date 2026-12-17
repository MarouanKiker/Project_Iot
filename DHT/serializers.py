from rest_framework import serializers
from .models import Dht11


class DHT11serialize(serializers.ModelSerializer):
    temperature = serializers.FloatField(allow_null=True)
    humidity = serializers.FloatField(min_value=0, max_value=100)

    class Meta:
        model = Dht11
        fields = ["id", "temperature", "humidity", "date"]

    def to_internal_value(self, data):
        if isinstance(data, dict) and "temp" in data:
            data = {"temperature": data.get("temp"), "humidity": data.get("hum")}
        return super().to_internal_value(data)
