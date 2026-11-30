FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
RUN python -m pip install --no-cache-dir numpy==2.2.6 && python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.6.0
COPY fetch_public.py source-manifest.json /tmp/
RUN python /tmp/fetch_public.py /tmp/source-manifest.json /app/agent_view && rm /tmp/fetch_public.py /tmp/source-manifest.json
WORKDIR /app
