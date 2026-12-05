# NOVA AI — Discord Chat Bot

Gotowy starter bota Discord o wyrazistej osobowości AI. NOVA potrafi prowadzić rozmowy, dyskutować, żartować, odpowiadać na pytania i pamiętać ostatnie wiadomości w danym kanale. Osobowość edytujesz w `prompts/personality.md`.

> NOVA jest oryginalną postacią inspirowaną ogólnym klimatem interaktywnych AI/streamerów. Nie kopiuje Neuro-samy, jej tożsamości ani konkretnych wypowiedzi.

## Funkcje

- rozmowa po polsku i angielsku;
- wspólny kontekst dla kanału Discord;
- pamięć ostatnich wiadomości przechowywana w SQLite;
- odpowiedzi na wzmianki, odpowiedzi na wiadomości bota i `!ai treść`;
- wiadomości prywatne z botem;
- opcjonalny tryb aktywnego kanału;
- komendy slash: `/ask`, `/reset`, `/about`, `/ping`.

## Wymagania

- Python 3.10 lub nowszy;
- bot Discord utworzony w Discord Developer Portal;
- klucz API OpenAI i model dostępny na koncie API.

Korzystanie z API modelu może generować opłaty. Sam bot Discord nie zapewnia bezpłatnego dostępu do modelu.

## Konfiguracja Discord

1. Otwórz https://discord.com/developers/applications i utwórz aplikację.
2. W zakładce Bot utwórz bota i skopiuj token.
3. Włącz `Message Content Intent` w Privileged Gateway Intents.
4. W OAuth2 → URL Generator wybierz scope `bot` oraz `applications.commands`.
5. Nadaj uprawnienia `View Channels`, `Send Messages`, `Read Message History` i `Use Application Commands`.
6. Użyj wygenerowanego URL, aby dodać bota na serwer. Nie dawaj mu Administratora, jeśli nie jest to konieczne.

## Instalacja

Skopiuj `.env.example` do `.env`, uzupełnij `DISCORD_TOKEN` i `OPENAI_API_KEY`, a potem:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m src.main
```

## Jak rozmawiać

- `@NOVA Co sądzisz o grach soulslike?`
- odpowiedz na wiadomość bota;
- `!ai wymyślmy nazwę dla drużyny`;
- napisz do bota w DM;
- `/ask tekst: ...`.

`/reset` czyści historię rozmowy w aktualnym kanale/DM, `/about` pokazuje informacje, a `/ping` sprawdza połączenie.

## Tryb aktywnego kanału

W `ACTIVE_CHANNEL_IDS` podaj ID kanałów, gdzie bot ma odpowiadać na każdą wiadomość:

```env
ACTIVE_CHANNEL_IDS=123456789012345678,987654321098765432
```

ID kanału skopiujesz po włączeniu Developer Mode w ustawieniach Discord. Ten tryb zużywa tokeny API przy każdej wiadomości — zacznij od jednego kanału testowego.

## Osobowość

Edytuj `prompts/personality.md`, aby zmienić imię, styl, humor, sarkazm, długość odpowiedzi i zasady dyskusji. Po zmianie zrestartuj bota.

## Prywatność

Historia jest przechowywana lokalnie w `data/nova.sqlite3`, osobno per kanał/DM. `/reset` czyści historię aktualnego kanału. Do API AI wysyłana jest treść wiadomości i ograniczona historia konwersacji. Nie przesyłaj haseł ani poufnych danych.

## Testy

```bash
python -m unittest discover -s tests -v
```

## Docker

```bash
docker build -t nova-discord .
docker run --env-file .env -v nova-data:/app/data nova-discord
```

## Struktura

```text
nova-ai-discord/
├── prompts/personality.md
├── src/{ai,config,database,main,utils}.py
├── tests/test_utils.py
├── .env.example
├── Dockerfile
└── requirements.txt
```
