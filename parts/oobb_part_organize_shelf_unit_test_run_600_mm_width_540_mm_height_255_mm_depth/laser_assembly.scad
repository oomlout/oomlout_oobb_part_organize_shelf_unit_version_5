// Millimetres. X right, Y up, Z towards the back.
// left
color("#00B1B7") translate([0,3,0]) multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]]) linear_extrude(3)
difference() {
  polygon([[0.0, 0.0], [0.0, 255.0], [534.0, 255.0], [534.0, 0.0]]);
  translate([177,45]) circle(r=3.3, $fn=96);
  translate([177,210]) circle(r=3.3, $fn=96);
  translate([357,45]) circle(r=3.3, $fn=96);
  translate([357,210]) circle(r=3.3, $fn=96);
}
// right
color("#00B1B7") translate([597,3,0]) multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]]) linear_extrude(3)
difference() {
  polygon([[0.0, 0.0], [0.0, 255.0], [534.0, 255.0], [534.0, 0.0]]);
  translate([177,45]) circle(r=3.3, $fn=96);
  translate([177,210]) circle(r=3.3, $fn=96);
  translate([357,45]) circle(r=3.3, $fn=96);
  translate([357,210]) circle(r=3.3, $fn=96);
}
// shelf_01
color("#00B1B7") translate([0,0.0,0]) multmatrix([[1,0,0,0],[0,0,1,0],[0,1,0,0],[0,0,0,1]]) linear_extrude(3)
difference() {
  polygon([[0.0, 0.0], [0.0, 255.0], [600.0, 255.0], [600.0, 0.0]]);
  translate([240,45]) circle(r=3.3, $fn=96);
  translate([240,210]) circle(r=3.3, $fn=96);
}
// shelf_02
color("#00B1B7") translate([3,178.5,0]) multmatrix([[1,0,0,0],[0,0,1,0],[0,1,0,0],[0,0,0,1]]) linear_extrude(3)
difference() {
  polygon([[0.0, 0.0], [0.0, 255.0], [594.0, 255.0], [594.0, 0.0], [238.575, 0.0], [238.575, 127.575], [235.425, 127.575], [235.425, 0.0]]);
  translate([417,60]) circle(r=3.3, $fn=96);
  translate([417,210]) circle(r=3.3, $fn=96);
}
// shelf_03
color("#00B1B7") translate([3,358.5,0]) multmatrix([[1,0,0,0],[0,0,1,0],[0,1,0,0],[0,0,0,1]]) linear_extrude(3)
difference() {
  polygon([[0.0, 0.0], [0.0, 255.0], [594.0, 255.0], [594.0, 0.0], [238.575, 0.0], [238.575, 127.575], [235.425, 127.575], [235.425, 0.0]]);
  translate([417,60]) circle(r=3.3, $fn=96);
  translate([417,210]) circle(r=3.3, $fn=96);
}
// shelf_04
color("#00B1B7") translate([0,537.0,0]) multmatrix([[1,0,0,0],[0,0,1,0],[0,1,0,0],[0,0,0,1]]) linear_extrude(3)
difference() {
  polygon([[0.0, 0.0], [0.0, 255.0], [600.0, 255.0], [600.0, 0.0]]);
  translate([240,45]) circle(r=3.3, $fn=96);
  translate([240,210]) circle(r=3.3, $fn=96);
}
// divider_full_01
color("#121212") translate([238.5,3.0,0]) multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]]) linear_extrude(3)
difference() {
  polygon([[534.0, 255.0], [534.0, 0.0], [0.0, 0.0], [0.0, 255.0], [175.425, 255.0], [175.425, 127.425], [178.575, 127.425], [178.575, 255.0], [355.425, 255.0], [355.425, 127.425], [358.575, 127.425], [358.575, 255.0]]);
}
// divider_01
color("#121212") translate([418.5,181.5,0]) multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]]) linear_extrude(3)
difference() {
  polygon([[0.0, 0.0], [0.0, 255.0], [177.0, 255.0], [177.0, 0.0]]);
}
