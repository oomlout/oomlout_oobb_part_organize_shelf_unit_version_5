union() {
linear_extrude(4)
difference() {
  polygon([[-22.6, -7.6], [-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, -7.6]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
  translate([-15,0]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(15) polygon([[-22.6, -6.1], [22.6, -6.1], [22.6, -7.6], [-22.6, -7.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [-6.1, 22.6], [-6.1, 6.1], [-22.6, 6.1]]);
  translate([0,0,4]) linear_extrude(15) polygon([[7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, 6.1], [6.1, 6.1], [6.1, 22.6]]);
}
