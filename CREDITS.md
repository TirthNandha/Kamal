# Credits & Attribution

Kamal is original work built for the Vibe2Ship hackathon. It stands on the following third-party
libraries, APIs, and services — all credited here and in code comments where used. No
forked-and-claimed code.

## Google technologies (the product's core)

| Technology | Used for |
|------------|----------|
| **Google Gemini API** (`google-genai` SDK) | The shipped product's reasoning brain: function-calling, structured JSON output, Google-Search grounding, URL context. Models: `gemini-2.5-flash`, `gemini-2.5-pro`. |
| **Google OAuth 2.0** (`google-auth`, `google-auth-oauthlib`) | Sign-in and scoped access to the user's Google data. |
| **Gmail API** (`google-api-python-client`) | Scanning threads for commitments; staging/sending drafts. |
| **Google Calendar API** | Free/busy lookup and creating time-boxed work blocks. |
| **Google Tasks API** | Creating tasks for subtasks. |
| **Google Drive API** | Filing generated deliverables. |
| **Google Speech-to-Text** (`google-cloud-speech`) | Voice commitment capture. |
| **Google Cloud Firestore** (`google-cloud-firestore`) | Serverless state storage. |
| **Google Cloud Run + Cloud Build** | Containerized build & hosting. |
| **Google Secret Manager** | Storing secrets in production. |

## Backend libraries (Python)

| Library | License | Used for |
|---------|---------|----------|
| [FastAPI](https://fastapi.tiangolo.com/) | MIT | Web framework / API |
| [Uvicorn](https://www.uvicorn.org/) | BSD-3 | ASGI server |
| [Pydantic](https://docs.pydantic.dev/) + pydantic-settings | MIT | Models, validation, config |
| [python-dotenv](https://github.com/theskumar/python-dotenv) | BSD-3 | Local env loading |
| [python-multipart](https://github.com/Kludex/python-multipart) | Apache-2.0 | File/voice uploads |
| [itsdangerous](https://github.com/pallets/itsdangerous) | BSD-3 | Signed session cookies |
| [cryptography](https://cryptography.io/) | Apache-2.0 / BSD | Encrypting OAuth tokens at rest |
| [httpx](https://www.python-httpx.org/) | BSD-3 | HTTP client |
| [pypdf](https://pypdf.readthedocs.io/) | BSD-3 | PDF text extraction |
| [pytest](https://pytest.org/) | MIT | Tests |
| google-api-python-client, google-auth, google-auth-oauthlib, google-auth-httplib2 | Apache-2.0 | Google API access |

## Frontend libraries (JavaScript/TypeScript)

| Library | License | Used for |
|---------|---------|----------|
| [React](https://react.dev/) | MIT | UI |
| [Vite](https://vitejs.dev/) | MIT | Build tooling / dev server |
| [TypeScript](https://www.typescriptlang.org/) | Apache-2.0 | Types |
| [Tailwind CSS](https://tailwindcss.com/) (v4 + `@tailwindcss/vite`) | MIT | Styling |
| [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react) | MIT | React fast-refresh |

## Development tooling

- **Claude Code** (Anthropic) was used as a coding assistant during development. It is a dev tool
  only — **the shipped application's intelligence is Google Gemini**, per the hackathon rules.

---

If any attribution is missing or incorrect, it is an oversight — please open an issue and it will
be corrected.
