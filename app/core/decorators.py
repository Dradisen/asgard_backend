from app.main import sio
import json

def validate_data(schema):
    def decorator(func):
        async def wrapper(sid, data):
            if isinstance(data, dict):
                try:
                    data = schema(**data)
                except Exception as e:
                    return await sio.emit('error', json.loads(e.json()))
            return await func(sid, data)
        return wrapper
    return decorator