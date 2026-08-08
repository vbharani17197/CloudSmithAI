FROM python:3.12-slim
WORKDIR /app

# Install Terraform CLI
RUN apt-get update && apt-get install -y --no-install-recommends \
        wget unzip ca-certificates gnupg && \
    wget -O terraform.zip https://releases.hashicorp.com/terraform/1.9.8/terraform_1.9.8_linux_amd64.zip && \
    unzip terraform.zip -d /usr/local/bin && rm terraform.zip && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
EXPOSE 8001
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
