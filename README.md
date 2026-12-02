# Controle fuzzy da temperatura de um aquário — Trabalho Final C213

Controlador fuzzy implementado no Node-RED que regula a temperatura de um aquário simulado, com troca de dados via MQTT e um dashboard para acompanhar e interagir com o experimento.

## Estrutura de pastas

```
node-red/           fluxos do Node-RED (.json); o fluxo final é fluxo_completo.json
codigo/             planta, controlador fuzzy, testes e scripts de análise (.js e .py)
dados/              logs e métricas dos experimentos (.csv)
imagens/graficos/   gráficos gerados pelos scripts
imagens/prints/     prints de tela do Node-RED e do dashboard
relatorio/          relatórios em PDF
```

## Como rodar

1. Instale o [Node-RED](https://nodered.org/docs/getting-started/local).
2. No Node-RED, abra **Menu → Gerenciar paleta → Instalar** e instale `@flowfuse/node-red-dashboard`.
3. Importe o fluxo: **Menu → Importar**, selecione `node-red/fluxo_completo.json`.
4. Clique em **Implementar**.
5. Abra o dashboard em <http://localhost:1880/dashboard>.

Para conferir o controlador fuzzy fora do Node-RED: `node codigo/testes_fuzzy.js`.

## Reproduzir os resultados da seção 4.10

Na raiz do repositório:

```
node codigo/experimentos_malha_fechada.js
python codigo/graficos_resultados.py
```
