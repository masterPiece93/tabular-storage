# Cloud Tasks Locally

## Starting Ngrok 

- run Ngrok in docker
    ```sh
    docker run -it -p 4040:4040 --network="host" -e NGROK_AUTHTOKEN=3BkRdXRFvdMEN8K9H18Fh3dSn2D_4PZvSyQp279vrdnkMS7do ngrok/ngrok:latest http localhost:8000
    ```
    - assuming that you application django is running at `0.0.0.0:8000`
    > Ngrok with generate a hostname & print on screen . It will look somewhat like : `*.ngrok-free.dev`

- add the following in you ALLOWED_HOSTS entry of your `settings.py` file:
    - ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0', '<generated-value>.ngrok-free.dev', '.ngrok-free.app']

- now update the `.env` file with this entry :
    `TASK_HANDLER_URL=https://<generated-value>.ngrok-free.dev/api/process/process_upload/`
    