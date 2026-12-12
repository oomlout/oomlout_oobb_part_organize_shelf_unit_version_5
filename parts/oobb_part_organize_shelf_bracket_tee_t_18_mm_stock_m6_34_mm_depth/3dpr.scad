difference() {
union() {
linear_extrude(4)
difference() {
  polygon([[-25.6, -10.6], [-25.6, 10.6], [-10.6, 10.6], [-10.6, 25.6], [10.6, 25.6], [10.6, 10.6], [25.6, 10.6], [25.6, -10.6]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
  translate([-15,0]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(30) polygon([[-25.6, -9.1], [25.6, -9.1], [25.6, -10.6], [-25.6, -10.6]]);
  translate([0,0,4]) linear_extrude(30) polygon([[-25.6, 10.6], [-10.6, 10.6], [-10.6, 25.6], [-9.1, 25.6], [-9.1, 9.1], [-25.6, 9.1]]);
  translate([0,0,4]) linear_extrude(30) polygon([[10.6, 25.6], [10.6, 10.6], [25.6, 10.6], [25.6, 9.1], [9.1, 9.1], [9.1, 25.6]]);
}
translate([0,-9.85,26.5]) rotate([90, 0, 0]) cylinder(d=6.6,h=2.5,center=true,$fn=64);
}
