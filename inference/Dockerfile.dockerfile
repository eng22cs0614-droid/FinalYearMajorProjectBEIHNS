FROM public.ecr.aws/lambda/python:3.11

RUN pip install --upgrade pip

RUN pip install torch==2.1.0+cpu --extra-index-url https://download.pytorch.org/whl/cpu

RUN pip install numpy==1.26.4 boto3

COPY . ${LAMBDA_TASK_ROOT}/

CMD ["inference.app.handler"]