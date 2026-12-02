from django.db import models


class Medicamento(models.Model):
    ativo = models.BooleanField(default=True)
    nome = models.CharField(max_length=150)
    principio_ativo = models.CharField(max_length=150)
    concentracao = models.CharField(max_length=50)
    forma_farmaceutica = models.CharField(max_length=50)

    ativo = models.BooleanField(default=True)

    volume = models.CharField(max_length=50, blank=True)
    apresentacao = models.CharField(max_length=100, blank=True)
    indicacao = models.TextField(blank=True)
    descricao = models.TextField(blank=True)
    bula_texto = models.TextField(blank=True)

    imagem = models.ImageField(
        upload_to='medicamentos/',
        blank=True,
        null=True
    )

    bula_pdf = models.FileField(
        upload_to='bulas/',
        blank=True,
        null=True
    )

    estoque_minimo = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.nome


class Lote(models.Model):
    medicamento = models.ForeignKey(
        Medicamento,
        # Impede apagar o medicamento e perder a referência dos lotes existentes.
        on_delete=models.PROTECT,
        related_name='lotes'
    )

    numero_lote = models.CharField(max_length=50)
    quantidade = models.PositiveIntegerField(default=0)

    data_fabricacao = models.DateField()
    data_validade = models.DateField()

    def __str__(self):
        return f"{self.medicamento.nome} - {self.numero_lote}"