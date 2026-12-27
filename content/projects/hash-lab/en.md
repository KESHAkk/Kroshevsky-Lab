## Why are 12 and 17 together?

Both leave remainder 2 when divided by 5. The chain keeps both values. A lookup for 17 checks keys inside the bucket.

Switch to 7 buckets. The keys stay the same but the bucket indices change. Under uniform hashing the average lookup cost is O(1 + n/m) for n keys and m buckets. A single long chain can cost O(n).
