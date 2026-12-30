C=/home/claude/work/cast
python3 shell.py $C/MH_Callum_Body.fbx callum hoodie 70; python3 shell.py $C/MH_Joyce_Body.fbx joyce cardigan 70; python3 shell.py $C/MH_Gareth_Body.fbx gareth driverjacket 70
for n in Callum Joyce Gareth; do c=$(echo $n | tr A-Z a-z); python3 shell.py $C/MH_${n}_Body.fbx $c ankle; done
python3 shell.py $C/MH_Callum_Body.fbx callum jeans 70; python3 shell.py $C/MH_Joyce_Body.fbx joyce slacks 70; python3 shell.py $C/MH_Gareth_Body.fbx gareth slacks 70; echo "shells done"
