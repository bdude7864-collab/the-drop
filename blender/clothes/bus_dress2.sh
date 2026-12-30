run() { python3 dress.py $1 $2 $3 2>&1 | grep -v "FBX\|Unwrap"; }
run callum ankle 2048; run joyce ankle 2048; run gareth ankle 2048
TD_ABOVE=0.93 run callum jeans 4096; TD_ABOVE=0.85 run joyce slacks 4096; TD_ABOVE=0.90 run gareth slacks 4096
run callum hoodie 4096; python3 hood.py callum /home/claude/work/cast/MH_Callum_Body.fbx hoodie Callum_Knit 0.0135 0.0410 0.0305 2>&1 | grep hood; run joyce cardigan 4096; run gareth driverjacket 4096; echo "all dressed again"
