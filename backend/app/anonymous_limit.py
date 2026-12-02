import time
from starlette.responses import JSONResponse


class AnonymousLimitMiddleware:
    """Bound unauthenticated traffic per worker; authenticated quotas use PostgreSQL."""
    def __init__(self,app): self.app=app;self.window=0;self.counts={}

    async def __call__(self,scope,receive,send):
        if scope['type']!='http': return await self.app(scope,receive,send)
        window=int(time.monotonic())//60
        if window!=self.window: self.counts.clear();self.window=window
        peer=(scope.get('client') or ('unknown',0))[0]
        if peer not in self.counts and len(self.counts)>=10000:
            return await JSONResponse({'detail':'Service request limit reached'},status_code=429,headers={'Retry-After':'60'})(scope,receive,send)
        # Never trust a browser-provided forwarding header as an identity.
        self.counts[peer]=self.counts.get(peer,0)+1
        if self.counts[peer]>600:
            return await JSONResponse({'detail':'Request limit reached. Try again in the next minute.'},status_code=429,headers={'Retry-After':'60'})(scope,receive,send)
        await self.app(scope,receive,send)
