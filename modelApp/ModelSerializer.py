from rest_framework import serializers

from .models import FiguraFumo


class FiguraSerializer(serializers.ModelSerializer):
    class Meta:
        model = FiguraFumo
        fields = '__all__'
