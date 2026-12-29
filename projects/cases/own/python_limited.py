"""run_case_full.py with fewer programs at the same time (AT_ONCE), so that slow imports do not disturb short time limits."""
import asyncio
import os

import run_case_full

gate = asyncio.Semaphore(int(os.environ.get("AT_ONCE", 10)))
once = run_case_full.once


async def limited(*job):
    async with gate:
        return await once(*job)

run_case_full.once = limited
asyncio.run(run_case_full.main())
