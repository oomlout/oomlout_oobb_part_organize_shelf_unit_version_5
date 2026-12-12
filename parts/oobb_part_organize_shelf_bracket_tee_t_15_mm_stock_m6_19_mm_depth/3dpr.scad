union() {
linear_extrude(4)
difference() {
  polygon([[-24.1, -9.1], [-24.1, 9.1], [-9.1, 9.1], [-9.1, 24.1], [9.1, 24.1], [9.1, 9.1], [24.1, 9.1], [24.1, -9.1]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
  translate([-15,0]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(15) polygon([[-24.1, -7.6], [24.1, -7.6], [24.1, -9.1], [-24.1, -9.1]]);
  translate([0,0,4]) linear_extrude(15) polygon([[-24.1, 9.1], [-9.1, 9.1], [-9.1, 24.1], [-7.6, 24.1], [-7.6, 7.6], [-24.1, 7.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[9.1, 24.1], [9.1, 9.1], [24.1, 9.1], [24.1, 7.6], [7.6, 7.6], [7.6, 24.1]]);
}
