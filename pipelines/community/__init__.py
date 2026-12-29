"""Community: legge i commenti dalle API ufficiali, li classifica, risponde per far continuare
la conversazione, nasconde solo lo spam evidente e trasforma le richieste ricorrenti in script.

    python3 -m pipelines.community giro --mock     prova sui commenti finti
    python3 -m pipelines.community giro            commenti veri (invia solo con DRY_RUN=false)
"""
