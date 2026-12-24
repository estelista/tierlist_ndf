"""Copia as fotos dos comentários de outro servidor para o armazenamento atual.

Usado na mudança de hospedagem: as fotos ficavam no disco da API antiga e passam para o
Storage do Supabase. Os registros do banco não mudam: cada arquivo é salvo com o mesmo nome.

    python manage.py copiar_fotos https://endereco-da-api-antiga
"""

import requests
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError

from mural.models import FotoComentario


class Command(BaseCommand):
    help = "Copia as fotos dos comentários de outro servidor para o armazenamento atual."

    def add_arguments(self, parser):
        parser.add_argument("origem", help="Endereço da API antiga, ex.: https://api-antiga.exemplo.com")

    def handle(self, *args, origem, **options):
        origem = origem.rstrip("/")
        copiadas = puladas = 0
        falhas = []
        for foto in FotoComentario.objects.all():
            nome = foto.imagem.name
            if default_storage.exists(nome):
                puladas += 1
                continue
            try:
                resposta = requests.get(f"{origem}/media/{nome}", timeout=30)
                resposta.raise_for_status()
            except requests.RequestException as erro:
                falhas.append(f"{nome}: {erro}")
                continue
            salvo = default_storage.save(nome, ContentFile(resposta.content))
            if salvo != nome:  # o armazenamento renomeou: o registro passa a apontar para o novo
                foto.imagem.name = salvo
                foto.save(update_fields=["imagem"])
            copiadas += 1

        self.stdout.write(f"{copiadas} foto(s) copiada(s), {puladas} já estavam lá.")
        if falhas:
            raise CommandError("Não foi possível copiar:\n" + "\n".join(falhas))
