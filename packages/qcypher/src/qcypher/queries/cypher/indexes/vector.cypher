CREATE VECTOR INDEX {index_name} IF NOT EXISTS
FOR (d:{label})
ON d.{var}
OPTIONS {indexConfig: {
  `vector.dimensions`: 2560,
  `vector.similarity_function`: 'cosine'
}}