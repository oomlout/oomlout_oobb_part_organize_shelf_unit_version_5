difference() {
union() {
linear_extrude(4)
difference() {
  polygon([[24.1, 9.1], [24.1, -9.1], [-9.1, -9.1], [-9.1, 24.1], [9.1, 24.1], [9.1, 9.1]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(30) polygon([[24.1, 7.6], [7.6, 7.6], [7.6, 24.1], [9.1, 24.1], [9.1, 9.1], [24.1, 9.1]]);
  translate([0,0,4]) linear_extrude(30) polygon([[24.1, -9.1], [-9.1, -9.1], [-9.1, 24.1], [-7.6, 24.1], [-7.6, -7.6], [24.1, -7.6]]);
}
translate([-8.35,0,26.5]) rotate([0, 90, 0]) cylinder(d=6.6,h=2.5,center=true,$fn=64);
}
