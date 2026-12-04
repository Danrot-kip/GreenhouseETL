
from loading.warehouse import initial_load_from_staging

BATCH_ID = "84028759-2CEA-4F54-BF17-450E54BAF56C"

result = initial_load_from_staging(BATCH_ID)

print(f"\nInitial load result: {result}")
