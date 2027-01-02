import cProfile
import pstats
import time
import lorem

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

    small_text = ' '.join(lorem.paragraph() for _ in range(1))
    large_text = ' '.join(lorem.paragraph() for _ in range(5))

    profiler = cProfile.Profile()
    profiler.enable()

    # start = time.perf_counter()

    assert cli.bm.bm.update_many(
        {'city': 'Reno'},
        {'$set': {'content': small_text}})
    assert cli.bm.bm.update_many(
        {'city': 'Philly'},
        {'$set': {'content': large_text}})

    profiler.disable()
    profiler.dump_stats("prof.dat")

    # print(time.perf_counter() - start)

if __name__ == "__main__":
    main()