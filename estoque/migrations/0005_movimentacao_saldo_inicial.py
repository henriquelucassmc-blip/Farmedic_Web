from django.db import migrations


def criar_saldos_iniciais(apps, schema_editor):
    Lote = apps.get_model('estoque', 'Lote')
    Movimentacao = apps.get_model('estoque', 'Movimentacao')
    banco = schema_editor.connection.alias
    Movimentacao.objects.using(banco).bulk_create(
        [
            Movimentacao(
                lote_id=lote.pk,
                tipo='entrada',
                quantidade=lote.quantidade,
                observacao='Saldo inicial',
            )
            for lote in Lote.objects.using(banco).iterator()
        ]
    )


class Migration(migrations.Migration):
    dependencies = [
        ('estoque', '0004_movimentacao'),
    ]

    operations = [
        migrations.RunPython(criar_saldos_iniciais, migrations.RunPython.noop),
    ]