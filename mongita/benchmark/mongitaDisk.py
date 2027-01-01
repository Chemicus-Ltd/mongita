import cProfile
import pstats
import time

from mongita import MongitaClientDisk
from mongita.benchmark.util import get_docs


def main():
    cli = MongitaClientDisk("/tmp/benchmark")

    try:
        cli.drop_database('bm')
        pass
    except:
        pass

    print("Generating...")
    cli.bm.bm.insert_many(get_docs(100000))
    print("Done...")

    profiler = cProfile.Profile()
    profiler.enable()

    # start = time.perf_counter()

    list(cli.bm.bm.find({'percent': {'$lt': .33}}))

    profiler.disable()
    profiler.dump_stats("prof.dat")

    # print(time.perf_counter() - start)

if __name__ == "__main__":
    main()