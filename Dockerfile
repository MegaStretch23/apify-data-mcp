# Minimal image for MCP directories (e.g. Glama) to build and introspect the server.
# stdio transport; tools/list works without a token, tool calls need APIFY_TOKEN.
FROM python:3.12-slim
WORKDIR /app
COPY apify_data_mcp.py .
ENV PYTHONUNBUFFERED=1
ENTRYPOINT ["python3", "/app/apify_data_mcp.py"]
