use pyo3::prelude::*;

#[pyfunction]
fn deform_points(points: Vec<(f64, f64)>, matrix: [f64; 6]) -> Vec<(f64, f64)> {
    let [a,b,c,d,tx,ty] = matrix;
    points.into_iter().map(|(x,y)| (a*x+c*y+tx,b*x+d*y+ty)).collect()
}

#[pymodule]
fn ash_native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add("API_VERSION", 1)?;
    m.add_function(wrap_pyfunction!(deform_points, m)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn affine_translation() {
        assert_eq!(deform_points(vec![(1.,2.)], [1.,0.,0.,1.,3.,4.]), vec![(4.,6.)]);
    }
    #[test]
    fn empty() {
        assert!(deform_points(vec![], [1.,0.,0.,1.,0.,0.]).is_empty());
    }
}
