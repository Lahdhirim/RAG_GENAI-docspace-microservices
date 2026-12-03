from config import REDIS_URL
from redis import Redis
from rq import Worker

if __name__ == "__main__":
    Worker(["parsing_jobs"], connection=Redis.from_url(REDIS_URL)).work()
