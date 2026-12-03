from django.db import models

class SeccionConica(models.Model):
    nombre = models.CharField(max_length=100)
    ecuacion_canonica = models.CharField(max_length=200)
    excentricidad = models.CharField(max_length=50)
    descripcion = models.TextField()
    aplicacion_real = models.TextField()
    imagen_url = models.URLField(blank=True, help_text="URL externa o ruta estática")

    def __str__(self):
        return self.nombre