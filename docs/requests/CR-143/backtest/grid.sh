for cfg in "4|3,3,3,3,3|1,1,1,1,1" "1|3,3,3,3,3|1,0.9,0.8,0.7,0.6" "1|3,5,5,5,5|1,0.8,0.8,0.7,0.6" "2|3,5,5,5,5|1,0.8,0.7,0.6,0.5" "1|3,3,3,3,3|1,0.7,0.7,0.7,0.7" "1|3,3,3,3,3|1,0.5,0.5,0.5,0.5" "1|3,5,5,5,5|1,0.6,0.5,0.5,0.5"; do
 IFS='|' read tm mn fx <<<"$cfg"
 echo "== TMAX=$tm MN=$mn DISC=$fx"
 TMAX=$tm MN=$mn FIXED=$fx python backtest.py 3 2>&1 | grep -E "^CHAIN|^added|share_ge|flag_nosale|sale_precision" | sed 's/.*sold_n.*//' 
done
