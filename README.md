# Andaaz Se

Turn a Hindi, Hinglish or English voice note into a recipe card. Stop recording or select an audio file to generate a card automatically, then cook along or save a PDF.

## Run locally on Windows

Use Python 3.12 and Node.js with npm. Run these PowerShell commands from the repository root. Skip installation if the environment is already set up.

~~~powershell
py -3.12 -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
npm.cmd --prefix frontend ci
if (!(Test-Path .env)) { Copy-Item .env.example .env }
~~~

The template uses local Whisper and a basic offline recipe parser. On first use Whisper may download about 500 MB of multilingual model files. Allow time for the download. To enable Amazon Bedrock, set RECIPE_MODEL_PROVIDER=bedrock in the root .env file. For workshop credentials run the following before starting the backend.

~~~powershell
.\backend\.venv\Scripts\python.exe backend\test_bedrock.py --setup
~~~

Paste each of the three temporary IAM values once into the hidden prompts. This saves them in the ignored root .env file and makes a small Bedrock request. The file contains plaintext credentials. Keep it private and never include it in a submission. Repeat setup and restart FastAPI when the session expires. A successful Converse check alone does not guarantee access to streaming and structured output through Strands.

Start FastAPI in one terminal.

~~~powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
~~~

Open a second terminal at the project root.

~~~powershell
npm.cmd --prefix frontend run dev -- --host 127.0.0.1
~~~

Open [Andaaz Se](http://127.0.0.1:5173). Check [service status](http://127.0.0.1:5173/health) for the configured providers. Use Ctrl+C in each terminal to stop. Vite proxies the API during development. For a separate static deployment, route /health and /voice-recipe to FastAPI on the same origin. This demo has no user authentication and should stay on localhost.

## Demo

For a repeatable audio test, try the [ginger tea recording and walkthrough](demo/README.md).

1. Select the spoken language. The default is Hinglish. Use **Record Voice Note** and stop when done, or **Upload Audio** to select a file up to 3 minutes and 20 MB.
2. The app transcribes and generates the card automatically. It uses the last amount in an explicit spoken correction. It can omit unclear details and flag a partial recipe. If the recording is too unclear, try another voice note.
3. Tick ingredients, follow **Cook along**, or use **Print or save PDF**. Expand **Replay voice note** below the recipe to listen to the recording. The transcript is not displayed. Choose **New voice note** to make another recipe.

## How it works

- React and Vite send the recording to FastAPI. The UI uses /voice-recipe. FastAPI discards the temporary file after transcription and returns the card without a transcript field. The older /transcribe-audio and /transcribe endpoints still return text to API clients. The separate legacy /upload-audio endpoint saves files under backend/uploads until manually removed.
- TRANSCRIBER_PROVIDER=local uses PyAV and faster-whisper on CPU. The model loads from the local AndaazSe/faster-whisper-small folder under LOCALAPPDATA when available, otherwise from the Hugging Face cache. Audio stays local in this mode.
- TRANSCRIBER_PROVIDER=aws opts into sending audio to Amazon Transcribe Streaming. It requires transcribe:StartStreamTranscription access. This workshop denied streaming, so local Whisper is the tested path. AWS failures fall back to Whisper. The mock option returns a fixed transcript.
- RECIPE_MODEL_PROVIDER=bedrock sends the automatically normalized transcript to Amazon Bedrock in us-east-1 using the Strands Agents SDK, GPT OSS Safeguard 20B and Pydantic validation. Check all generated recipes. The local fallback uses simple rules and can miss ingredients. The mock option uses those rules directly. Ollama is optional.
- AWS requests may incur charges. No S3 bucket is needed.

## Automatic estimates

The recipe card labels suggested additions and estimated amounts. If parts are unclear or the method is missing, a **Suggested recipe** uses the identifiable ingredients and may include a generated cooking method. This can require an additional Bedrock request. Turn off **Suggest missing amounts and steps** before recording to omit suggestions. An ordinary milk chai starts with one teaspoon each of tea leaves and sugar per two cups of combined milk and water. Sweetness is optional.

To enable Google Gemini for estimates, add GEMINI_API_KEY to the private root .env file and restart FastAPI. Get a key from [Google AI Studio](https://aistudio.google.com/apikey). Never use a VITE_ variable for a secret. With a key configured, recipe estimation can send the submitted text, dish name and ingredient list to Google. API charges may apply. Without a key, the existing recipe model and local chai rules supply suggestions. Estimates are approximate and do not update the spoken method.

## Checks

~~~powershell
.\backend\.venv\Scripts\python.exe -m unittest discover -s backend
npm.cmd --prefix frontend run build
~~~

The unit tests use simulated provider responses and require no AWS access. The optional live check uses the credentials saved in .env.

~~~powershell
.\backend\.venv\Scripts\python.exe backend\test_bedrock.py
~~~
