i=0
while IFS= read -r q; do i=$((i+1)); py scene_find.py -n 7 "$q" > "$1/f$i.txt" 2>&1 & [ $((i%6)) = 0 ] && wait; done; wait
for j in $(seq 1 $i); do cat "$1/f$j.txt"; done
