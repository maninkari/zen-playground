FROM python:3.11-alpine

WORKDIR /app

# Install dependencies
RUN pip install --no-cache-dir requests

# Copy the simulated client (shared root file — build context must be project root)
COPY simulate-client.py /app/

# Set environment
ENV ACS_URL=http://host.docker.internal:7547/acs
ENV SERIAL_NUMBER=DOCKER-CPE-001
ENV MANUFACTURER=DockerCPE
ENV INFORM_INTERVAL=30

# Run the client
CMD ["python", "simulate-client.py"]
